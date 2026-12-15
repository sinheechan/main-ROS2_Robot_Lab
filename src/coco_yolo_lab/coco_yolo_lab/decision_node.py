#!/usr/bin/env python3
"""감지 결과를 보고 로봇의 속도 명령(/cmd_vel)을 정하는 판단 노드"""

import json

import rclpy
from rclpy.node import Node
from rclpy.executors import ExternalShutdownException
from std_msgs.msg import String
from geometry_msgs.msg import Twist         # 로봇 속도 명령 표준 형식 (직선속도 + 회전속도)


class DecisionNode(Node):
    def __init__(self):
        super().__init__('decision_node')

        self.declare_parameter('target_class', 'person')  # 이 물체가 보이면 정지
        self.declare_parameter('forward_speed', 0.2)      # 평소 전진 속도 (m/s)

        self.target = str(self.get_parameter('target_class').value)
        self.speed = float(self.get_parameter('forward_speed').value)

        self.subscription = self.create_subscription(String, '/detections', self.callback, 10)

        # 왜 토픽 이름이 /cmd_vel 인가: ROS2 로봇 대부분이 이 이름으로 속도 명령을 받는 관례
        #                              → 나중에 실제 로봇·시뮬레이터에 그대로 연결 가능
        self.publisher = self.create_publisher(Twist, '/cmd_vel', 10)

        self.get_logger().info(f'판단 기준: "{self.target}" 보이면 정지, 아니면 {self.speed} m/s 전진')

    def callback(self, msg):
        """/detections 가 들어올 때마다 호출 → 행동 결정"""
        # 파라미터를 콜백마다 다시 읽음
        # 왜: __init__에서 한 번만 읽어두면, 실행 중 ros2 param set 으로 바꿔도 반영이 안 됨
        self.target = str(self.get_parameter('target_class').value)
        self.speed = float(self.get_parameter('forward_speed').value)

        detections = json.loads(msg.data)   # JSON 문자열 → 파이썬 리스트

        # 감지 목록에 목표 물체가 하나라도 있는지 검사
        found = any(d['class'] == self.target for d in detections)

        cmd = Twist()                       # 모든 값이 0으로 시작 (= 정지 상태)
        if found:
            cmd.linear.x = 0.0              # linear.x : 앞뒤 속도 (+ 전진, - 후진)
            self.get_logger().warning(f'{self.target} 감지 → 정지')
        else:
            cmd.linear.x = self.speed
            self.get_logger().info(f'{self.target} 없음 → 전진 {self.speed} m/s')
        # cmd.angular.z 는 회전 속도. 이번 실습에선 회전 없이 0 유지

        self.publisher.publish(cmd)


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
