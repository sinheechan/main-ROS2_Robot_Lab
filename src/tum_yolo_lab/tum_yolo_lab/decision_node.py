#!/usr/bin/env python3
"""감지 결과 + 깊이(거리)로 로봇 속도를 정하는 판단 노드

구독: /detections, /camera/depth/image_raw
발행: /cmd_vel (속도 명령)

규칙:
  목표 물체 없음            → 전진 (forward_speed)
  있는데 slow_distance 이내 → 감속 (slow_speed)
  있는데 stop_distance 이내 → 정지
  거리를 못 잼              → 감속 (안전 쪽으로)
  감지 결과가 timeout 초 이상 끊김 → 정지 (안전장치)
"""

import json
import time

import numpy as np
import rclpy
from rclpy.node import Node
from rclpy.executors import ExternalShutdownException
from sensor_msgs.msg import Image
from std_msgs.msg import String
from geometry_msgs.msg import Twist

from tum_yolo_lab.image_utils import msg_to_depth


class DecisionNode(Node):
    def __init__(self):
        super().__init__('decision_node')

        self.declare_parameter('target_class', 'person')
        self.declare_parameter('stop_distance', 1.5)
        self.declare_parameter('slow_distance', 2.5)
        self.declare_parameter('forward_speed', 0.3)
        self.declare_parameter('slow_speed', 0.1)
        self.declare_parameter('depth_scale', 5000.0)
        self.declare_parameter('timeout', 1.0)

        self.target = str(self.get_parameter('target_class').value)
        self.stop_d = float(self.get_parameter('stop_distance').value)
        self.slow_d = float(self.get_parameter('slow_distance').value)
        self.fwd = float(self.get_parameter('forward_speed').value)
        self.slow = float(self.get_parameter('slow_speed').value)
        self.scale = float(self.get_parameter('depth_scale').value)
        self.timeout = float(self.get_parameter('timeout').value)

        self.latest_depth = None          # 가장 최근 깊이 영상 (거리 계산용)
        self.last_det_time = time.monotonic()
        self.state = None                 # 직전 행동 (바뀔 때만 로그)

        self.create_subscription(Image, '/camera/depth/image_raw', self.depth_callback, 1)
        self.create_subscription(String, '/detections', self.det_callback, 10)
        self.pub = self.create_publisher(Twist, '/cmd_vel', 10)

        # 안전장치 타이머: 0.2초마다 감지 결과가 끊겼는지 검사
        self.create_timer(0.2, self.watchdog)

        self.get_logger().info(
            f'"{self.target}" 기준: {self.stop_d}m 이내 정지, {self.slow_d}m 이내 감속')

    def reload_params(self):
        """파라미터를 다시 읽음
        왜: __init__에서 한 번만 읽어두면 실행 중 ros2 param set 으로 바꿔도 반영이 안 됨"""
        self.target = str(self.get_parameter('target_class').value)
        self.stop_d = float(self.get_parameter('stop_distance').value)
        self.slow_d = float(self.get_parameter('slow_distance').value)
        self.fwd = float(self.get_parameter('forward_speed').value)
        self.slow = float(self.get_parameter('slow_speed').value)

    def depth_callback(self, msg):
        # 깊이는 계속 들어오니까 최신 것만 저장해 두고, 감지 결과가 올 때 꺼내 씀
        self.latest_depth = msg_to_depth(msg)

    def distance_in_box(self, bbox):
        """박스 안 깊이 값으로 물체까지 거리(m) 추정"""
        if self.latest_depth is None:
            return None
        h, w = self.latest_depth.shape
        x1, y1, x2, y2 = bbox
        # 박스 가장자리는 배경이 섞이니까 가운데 50% 영역만 사용
        cx1 = int(max(0, x1 + (x2 - x1) * 0.25))
        cx2 = int(min(w, x2 - (x2 - x1) * 0.25))
        cy1 = int(max(0, y1 + (y2 - y1) * 0.25))
        cy2 = int(min(h, y2 - (y2 - y1) * 0.25))
        region = self.latest_depth[cy1:cy2, cx1:cx2]
        valid = region[region > 0]        # 0 = 센서가 거리를 못 잰 픽셀 → 제외
        if valid.size == 0:
            return None
        # 중앙값: 튀는 값(노이즈)에 덜 흔들림
        return float(np.median(valid)) / self.scale

    def det_callback(self, msg):
        self.last_det_time = time.monotonic()
        self.reload_params()              # 실행 중 ros2 param set 으로 바꾼 값을 반영
        data = json.loads(msg.data)

        # 목표 물체들의 거리 중 가장 가까운 것
        distances = []
        found = False
        for d in data['detections']:
            if d['class'] == self.target:
                found = True
                dist = self.distance_in_box(d['bbox'])
                if dist is not None:
                    distances.append(dist)

        if not found:
            self.act('전진', self.fwd, f'{self.target} 없음')
        elif not distances:
            self.act('감속', self.slow, f'{self.target} 있음, 거리 측정 실패')
        else:
            nearest = min(distances)
            if nearest < self.stop_d:
                self.act('정지', 0.0, f'{self.target} {nearest:.2f}m')
            elif nearest < self.slow_d:
                self.act('감속', self.slow, f'{self.target} {nearest:.2f}m')
            else:
                self.act('전진', self.fwd, f'{self.target} {nearest:.2f}m (멀리 있음)')

    def watchdog(self):
        # 실제 로봇 필수 안전장치: 인식이 멈추면 "모르는 채로 달리지 않게" 정지
        if time.monotonic() - self.last_det_time > self.timeout:
            self.act('안전정지', 0.0, f'감지 결과 {self.timeout}초 이상 없음')

    def act(self, state, speed, reason):
        cmd = Twist()
        cmd.linear.x = speed              # 앞뒤 속도 (m/s)
        self.pub.publish(cmd)
        if state != self.state:           # 행동이 바뀔 때만 로그
            log = self.get_logger().warning if speed == 0.0 else self.get_logger().info
            log(f'{state} ({speed} m/s) ← {reason}')
            self.state = state


def main(args=None):
    rclpy.init(args=args)
    node = DecisionNode()
    try:
        rclpy.spin(node)
    except (KeyboardInterrupt, ExternalShutdownException):
        pass
    finally:
        node.destroy_node()
        rclpy.try_shutdown()


if __name__ == '__main__':
    main()
