#!/usr/bin/env python3
"""컬러 영상에서 YOLO로 물체를 찾아 결과를 발행하는 노드

구독: /camera/color/image_raw
발행: /detections (JSON 문자열), /image_annotated (박스 그린 영상)
"""

import json
import os

import rclpy
from rclpy.node import Node
from rclpy.executors import ExternalShutdownException
from sensor_msgs.msg import Image
from std_msgs.msg import String
from ultralytics import YOLO

from tum_yolo_lab.image_utils import bgr_to_msg, msg_to_bgr


class YoloDetector(Node):
    def __init__(self):
        super().__init__('yolo_detector')

        self.declare_parameter('model_path', '~/datasets/models/yolo11n.pt')
        self.declare_parameter('conf', 0.5)

        model_path = os.path.expanduser(self.get_parameter('model_path').value)
        self.conf = float(self.get_parameter('conf').value)
        if not os.path.isfile(model_path):
            raise FileNotFoundError(f'모델 파일이 없음: {model_path}')

        # 모델은 켜질 때 한 번만 로딩 (프레임마다 부르면 매우 느림)
        self.get_logger().info(f'YOLO 모델 불러오는 중: {model_path}')
        self.model = YOLO(model_path)

        # 큐크기 1: 30Hz 영상을 CPU가 다 못 따라가므로, 밀린 영상은 버리고 최신 것만 처리
        #          (실시간 로봇에선 "지금" 장면이 중요해서 이렇게 함)
        self.sub = self.create_subscription(Image, '/camera/color/image_raw', self.callback, 1)
        self.det_pub = self.create_publisher(String, '/detections', 10)
        self.img_pub = self.create_publisher(Image, '/image_annotated', 10)

        self.count = 0
        self.get_logger().info('준비 완료, 영상 기다리는 중')

    def callback(self, msg):
        frame = msg_to_bgr(msg)
        result = self.model(frame, conf=self.conf, verbose=False)[0]

        detections = []
        for box in result.boxes:
            cls_id = int(box.cls[0])
            detections.append({
                'class': result.names[cls_id],
                'conf': round(float(box.conf[0]), 3),
                'bbox': [round(v, 1) for v in box.xyxy[0].tolist()],  # [x1, y1, x2, y2] 픽셀
            })

        # 영상의 촬영 시각도 같이 담아서, 판단 노드가 "얼마나 오래된 결과인지" 알 수 있게 함
        out = String()
        out.data = json.dumps({
            'stamp': msg.header.stamp.sec + msg.header.stamp.nanosec * 1e-9,
            'detections': detections,
        })
        self.det_pub.publish(out)

        annotated = bgr_to_msg(result.plot())
        annotated.header = msg.header
        self.img_pub.publish(annotated)

        self.count += 1
        if self.count % 5 == 0:           # 5번에 한 번만 로그 (화면 도배 방지)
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
