#!/usr/bin/env python3
"""/image_raw 사진을 받아 YOLO로 물체를 찾고, 결과를 발행하는 노드"""

import json                                 # 감지 결과를 문자열(JSON)로 포장
import os

import rclpy
from rclpy.node import Node
from rclpy.executors import ExternalShutdownException
from sensor_msgs.msg import Image
from std_msgs.msg import String             # 문자열 메시지 형식
from cv_bridge import CvBridge
from ultralytics import YOLO                # YOLO 모델 불러오기


class YoloDetector(Node):
    def __init__(self):
        super().__init__('yolo_detector')

        # ── 파라미터 ──
        self.declare_parameter('model_path', '~/datasets/models/yolo11n.pt')
        self.declare_parameter('conf', 0.5)  # 신뢰도 기준: 이 값 이상인 감지만 인정 (0~1)

        model_path = os.path.expanduser(self.get_parameter('model_path').value)
        self.conf = float(self.get_parameter('conf').value)

        if not os.path.isfile(model_path):
            raise FileNotFoundError(f'모델 파일이 없음: {model_path}')

        # ── 모델 불러오기 ──
        # 왜 __init__에서 하나: 모델 로딩은 몇 초 걸려서, 사진마다 부르면 엄청 느려짐
        #                      노드가 켜질 때 딱 한 번만 불러둠
        self.get_logger().info(f'YOLO 모델 불러오는 중: {model_path}')
        self.model = YOLO(model_path)
        self.bridge = CvBridge()

        # ── 구독자(Subscriber) ──
        # create_subscription(메시지형식, '토픽이름', 받을때_호출할_함수, 큐크기)
        # 큐크기 1: CPU 추론이 느려서 사진이 쌓이면 지연이 커짐 → 가장 최신 사진만 처리
        self.subscription = self.create_subscription(Image, '/image_raw', self.image_callback, 1)

        # ── 발행자 2개 ──
        self.det_pub = self.create_publisher(String, '/detections', 10)      # 감지 결과 (글자)
        self.img_pub = self.create_publisher(Image, '/image_annotated', 10)  # 박스 그린 사진

        self.get_logger().info('준비 완료, /image_raw 기다리는 중')

    def image_callback(self, msg):
        """/image_raw 에 사진이 들어올 때마다 자동 호출"""
        # ROS2 Image 메시지 → OpenCV 배열로 되돌리기
        frame = self.bridge.imgmsg_to_cv2(msg, desired_encoding='bgr8')

        # YOLO 추론
        #   conf=   : 신뢰도 기준 미만은 버림
        #   verbose : YOLO 자체 출력 끄기 (우리 로그만 보이게)
        #   [0]     : 사진 1장을 넣었으니 결과도 1개 → 첫 번째 꺼냄
        result = self.model(frame, conf=self.conf, verbose=False)[0]

        # 감지된 박스들을 보기 쉬운 리스트로 정리
        detections = []
        for box in result.boxes:
            cls_id = int(box.cls[0])        # 클래스 번호 (예: 0 = person)
            detections.append({
                'class': result.names[cls_id],                       # 번호 → 이름 ('person')
                'conf': round(float(box.conf[0]), 3),                # 신뢰도
                'bbox': [round(v, 1) for v in box.xyxy[0].tolist()],  # 박스 좌표 [x1, y1, x2, y2]
            })

        # ── 감지 결과 발행 ──
        # 왜 JSON 문자열로 보내나: 입문 단계에서 전용 메시지 형식을 새로 만들지 않고
        #                         기본 String 하나로 여러 정보를 담기 위해
        #                         (실무에선 vision_msgs 같은 전용 형식을 씀)
        det_msg = String()
        det_msg.data = json.dumps(detections)
        self.det_pub.publish(det_msg)

        # ── 박스 그린 사진 발행 (사람 눈으로 확인용) ──
        annotated = result.plot()           # YOLO가 박스와 라벨을 그려준 사진 배열
        img_msg = self.bridge.cv2_to_imgmsg(annotated, encoding='bgr8')
        img_msg.header = msg.header         # 원본 사진의 시간·이름표를 그대로 이어받음
        self.img_pub.publish(img_msg)

        names = ', '.join(d['class'] for d in detections) or '없음'
        self.get_logger().info(f'감지 {len(detections)}개: {names}')


def main(args=None):
    rclpy.init(args=args)
    node = YoloDetector()
    try:
        rclpy.spin(node)
    except (KeyboardInterrupt, ExternalShutdownException):
        pass
    finally:
        node.destroy_node()
        rclpy.try_shutdown()


if __name__ == '__main__':
    main()
