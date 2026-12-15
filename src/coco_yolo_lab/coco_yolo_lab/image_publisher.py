#!/usr/bin/env python3
"""사진 폴더를 카메라처럼 흉내 내서 /image_raw 토픽으로 사진을 1장씩 발행하는 노드"""

import os                                   # 폴더 안 파일 목록, 경로 처리

import cv2                                  # 사진 파일 읽기 (OpenCV)
import rclpy                                # ROS2 파이썬 라이브러리 (노드 시작/종료)
from rclpy.node import Node                 # 모든 노드의 부모 클래스
from rclpy.executors import ExternalShutdownException
from sensor_msgs.msg import Image           # ROS2 이미지 메시지 형식
from cv_bridge import CvBridge              # OpenCV 이미지 → ROS2 이미지 변환기


class ImagePublisher(Node):                 # Node를 상속받아야 ROS2 노드가 됨
    def __init__(self):
        # 노드 이름 등록 → ros2 node list 에 /image_publisher 로 표시됨
        super().__init__('image_publisher')

        # ── 파라미터 선언 ──
        # 코드를 고치지 않고 실행할 때 값을 바꿀 수 있게 "설정 다이얼"을 만들어 둠
        # declare_parameter('이름', 기본값)
        self.declare_parameter('image_dir', '~/datasets/coco/sample')  # 사진 폴더
        self.declare_parameter('fps', 1.0)       # 1초에 몇 장 보낼지
        self.declare_parameter('loop', True)     # 마지막 사진 후 처음부터 반복할지

        # 선언한 파라미터의 실제 값 읽기
        # expanduser: '~' 를 /home/gmlck 으로 바꿔줌 (ROS2는 ~ 를 자동으로 안 풀어줌)
        image_dir = os.path.expanduser(self.get_parameter('image_dir').value)
        fps = float(self.get_parameter('fps').value)
        self.loop = bool(self.get_parameter('loop').value)

        # ── 사진 파일 목록 만들기 ──
        # 폴더가 없으면 바로 알려주고 종료 (조용히 아무것도 안 하는 것보다 원인 찾기 쉬움)
        if not os.path.isdir(image_dir):
            raise FileNotFoundError(f'사진 폴더가 없음: {image_dir}')

        exts = ('.jpg', '.jpeg', '.png')
        # sorted: 항상 같은 순서로 보내야 결과를 비교하기 쉬움
        self.files = sorted(
            os.path.join(image_dir, f)
            for f in os.listdir(image_dir)
            if f.lower().endswith(exts)
        )
        if not self.files:
            raise FileNotFoundError(f'사진 파일이 없음: {image_dir}')

        self.index = 0                      # 지금 몇 번째 사진을 보낼 차례인지
        self.bridge = CvBridge()

        # ── 발행자(Publisher) 만들기 ──
        # create_publisher(메시지형식, '토픽이름', 큐크기)
        # 큐크기 10: 받는 쪽이 느릴 때 최대 10개까지 보관
        self.publisher = self.create_publisher(Image, '/image_raw', 10)

        # ── 타이머 만들기 ──
        # 1/fps 초마다 timer_callback 함수를 자동 호출 (fps=1.0 → 1초마다)
        # 왜 while 반복문을 안 쓰나: 타이머를 써야 ROS2가 다른 일(종료 신호 등)도 같이 처리함
        self.timer = self.create_timer(1.0 / fps, self.timer_callback)

        self.get_logger().info(f'사진 {len(self.files)}장 준비 완료, {fps}장/초로 발행 시작')

    def timer_callback(self):
        """타이머가 울릴 때마다 사진 1장을 읽어서 발행"""
        # 마지막 사진까지 보냈으면 처음으로 돌아가거나(loop) 멈춤
        if self.index >= len(self.files):
            if self.loop:
                self.index = 0
            else:
                self.get_logger().info('모든 사진 발행 완료')
                self.timer.cancel()         # 타이머 정지
                return

        path = self.files[self.index]
        self.index += 1

        frame = cv2.imread(path)            # 사진을 숫자 배열(BGR)로 읽기
        if frame is None:                   # 깨진 파일이면 건너뜀
            self.get_logger().warning(f'읽기 실패, 건너뜀: {path}')
            return

        # OpenCV 배열 → ROS2 Image 메시지로 변환
        # bgr8: OpenCV 기본 색 순서(파랑-초록-빨강, 각 8비트)
        msg = self.bridge.cv2_to_imgmsg(frame, encoding='bgr8')
        msg.header.stamp = self.get_clock().now().to_msg()   # 언제 찍힌 사진인지 시간 기록
        msg.header.frame_id = 'camera'      # 어느 센서에서 왔는지 이름표

        self.publisher.publish(msg)         # 토픽으로 발행!
        self.get_logger().info(f'[{self.index}/{len(self.files)}] 발행: {os.path.basename(path)}')


def main(args=None):
    """ros2 run 으로 실행할 때 호출되는 시작점 (setup.py에 등록)"""
    rclpy.init(args=args)                   # ROS2 통신 시작
    node = ImagePublisher()
    try:
        rclpy.spin(node)                    # 노드를 계속 살려두며 타이머·메시지 처리 (Ctrl+C 전까지)
    except (KeyboardInterrupt, ExternalShutdownException):
        pass                                # Ctrl+C로 끌 때 에러 메시지 안 뜨게
    finally:
        node.destroy_node()                 # 노드 정리
        rclpy.try_shutdown()                # ROS2 통신 종료


if __name__ == '__main__':
    main()
