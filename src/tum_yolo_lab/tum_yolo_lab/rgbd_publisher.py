#!/usr/bin/env python3
"""TUM RGB-D 데이터셋을 "실제 카메라처럼" 촬영 시간에 맞춰 재생하는 노드

발행 토픽:
  /camera/color/image_raw  컬러 영상 (bgr8)
  /camera/depth/image_raw  깊이 영상 (16UC1, 값 5000 = 1m)
"""

import os
import time

import cv2
import rclpy
from rclpy.node import Node
from rclpy.executors import ExternalShutdownException
from sensor_msgs.msg import Image

from tum_yolo_lab.image_utils import bgr_to_msg, depth_to_msg
from tum_yolo_lab.tum_dataset import load_sequence


class RgbdPublisher(Node):
    def __init__(self):
        super().__init__('rgbd_publisher')

        # ── 파라미터 ──
        self.declare_parameter('dataset_dir', '~/datasets/tum/rgbd_dataset_freiburg3_walking_xyz')
        self.declare_parameter('rate', 1.0)           # 재생 속도 배율
        self.declare_parameter('loop', True)
        self.declare_parameter('max_time_diff', 0.02)

        dataset_dir = os.path.expanduser(self.get_parameter('dataset_dir').value)
        self.rate = float(self.get_parameter('rate').value)
        self.loop = bool(self.get_parameter('loop').value)
        max_diff = float(self.get_parameter('max_time_diff').value)

        # ── 컬러-깊이 사진 짝 목록 만들기 ──
        self.frames = load_sequence(dataset_dir, max_diff)
        if not self.frames:
            raise RuntimeError(f'짝지어진 프레임이 없음: {dataset_dir}')

        # ── 발행자 2개 ──
        # 토픽 이름은 실제 RGB-D 카메라(RealSense 등) 드라이버의 관례를 따름
        self.color_pub = self.create_publisher(Image, '/camera/color/image_raw', 10)
        self.depth_pub = self.create_publisher(Image, '/camera/depth/image_raw', 10)

        self.index = -1                   # 마지막으로 발행한 프레임 번호
        self.start_wall = time.monotonic()  # 재생 시작 시각 (컴퓨터 시계)
        self.t0 = self.frames[0][0]       # 데이터의 첫 촬영 시각

        # ── 타이머: 1초에 100번 "지금 보낼 프레임이 있나" 확인 ──
        # 왜 고정 fps가 아니라 촬영 시간 기준인가:
        #   실제 카메라는 처리 속도와 상관없이 시간이 흐르면 다음 장면을 찍음.
        #   그래서 "재생 시작 후 흐른 시간"에 해당하는 프레임을 찾아 보냄 (실시간 재현)
        self.timer = self.create_timer(0.01, self.timer_callback)

        duration = self.frames[-1][0] - self.t0
        self.get_logger().info(
            f'프레임 {len(self.frames)}개, 길이 {duration:.1f}초, 재생 속도 x{self.rate} 로 시작')

    def timer_callback(self):
        # 지금까지 흐른 시간 → 데이터 안의 "현재 시각"
        elapsed = (time.monotonic() - self.start_wall) * self.rate
        target_time = self.t0 + elapsed

        # 현재 시각까지 찍힌 프레임 중 가장 최신 번호 찾기
        new_index = self.index
        while new_index + 1 < len(self.frames) and self.frames[new_index + 1][0] <= target_time:
            new_index += 1

        # 끝까지 다 보냈으면 처음부터 다시
        if new_index == len(self.frames) - 1 and self.index == new_index:
            if self.loop:
                self.get_logger().info('끝까지 재생, 처음부터 반복')
                self.index = -1
                self.start_wall = time.monotonic()
            return

        if new_index == self.index:       # 아직 다음 프레임 시각이 안 됨
            return
        self.index = new_index

        stamp, rgb_path, depth_path = self.frames[self.index]
        color = cv2.imread(rgb_path, cv2.IMREAD_COLOR)        # 컬러 → uint8 BGR
        depth = cv2.imread(depth_path, cv2.IMREAD_UNCHANGED)  # 깊이 → uint16 그대로 (변환하면 거리 값이 깨짐)
        if color is None or depth is None:
            self.get_logger().warning(f'읽기 실패, 건너뜀: {rgb_path}')
            return

        now = self.get_clock().now().to_msg()  # 지금 시각을 촬영 시각으로 기록 (실시간 카메라처럼)

        color_msg = bgr_to_msg(color)
        color_msg.header.stamp = now
        color_msg.header.frame_id = 'camera_color'
        depth_msg = depth_to_msg(depth)
        depth_msg.header.stamp = now
        depth_msg.header.frame_id = 'camera_depth'

        self.color_pub.publish(color_msg)
        self.depth_pub.publish(depth_msg)

        if self.index % 30 == 0:          # 30장(약 1초)마다 한 번만 로그
            self.get_logger().info(f'[{self.index + 1}/{len(self.frames)}] 데이터 시각 {stamp - self.t0:.2f}s')


def main(args=None):
    rclpy.init(args=args)
    node = RgbdPublisher()
    try:
        rclpy.spin(node)
    except (KeyboardInterrupt, ExternalShutdownException):
        pass
    finally:
        node.destroy_node()
        rclpy.try_shutdown()


if __name__ == '__main__':
    main()
