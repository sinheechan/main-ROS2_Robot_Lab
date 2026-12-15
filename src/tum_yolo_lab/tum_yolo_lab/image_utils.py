"""OpenCV 배열 <-> ROS2 Image 메시지 변환 (cv_bridge 대체)

왜 직접 만드나: pip OpenCV 버전에 따라 cv_bridge가 KeyError를 내는 문제가 있어서,
               가로·세로·바이트만 채우는 단순한 변환을 직접 구현함
"""

import numpy as np
from sensor_msgs.msg import Image


def bgr_to_msg(frame):
    """컬러 사진(세로 x 가로 x 3, uint8, BGR) → Image 메시지"""
    frame = np.ascontiguousarray(frame, dtype=np.uint8)
    msg = Image()
    msg.height, msg.width = frame.shape[:2]
    msg.encoding = 'bgr8'                 # 파랑-초록-빨강, 각 8비트
    msg.is_bigendian = 0
    msg.step = msg.width * 3              # 한 줄의 바이트 수 (픽셀당 3바이트)
    msg.data = frame.tobytes()
    return msg


def depth_to_msg(depth):
    """깊이 사진(세로 x 가로, uint16) → Image 메시지"""
    depth = np.ascontiguousarray(depth, dtype=np.uint16)
    msg = Image()
    msg.height, msg.width = depth.shape[:2]
    msg.encoding = '16UC1'                # 부호 없는 16비트, 1채널 (픽셀 = 거리 값)
    msg.is_bigendian = 0
    msg.step = msg.width * 2              # 픽셀당 2바이트
    msg.data = depth.tobytes()
    return msg


def msg_to_bgr(msg):
    """Image 메시지(bgr8) → 컬러 사진 배열"""
    if msg.encoding != 'bgr8':
        raise ValueError(f'bgr8만 지원함: {msg.encoding}')
    arr = np.frombuffer(msg.data, dtype=np.uint8).reshape(msg.height, msg.step)
    # copy(): frombuffer 결과는 읽기 전용이라 수정 가능한 복사본으로
    return arr[:, :msg.width * 3].reshape(msg.height, msg.width, 3).copy()


def msg_to_depth(msg):
    """Image 메시지(16UC1) → 깊이 배열(uint16)"""
    if msg.encoding != '16UC1':
        raise ValueError(f'16UC1만 지원함: {msg.encoding}')
    arr = np.frombuffer(msg.data, dtype=np.uint16).reshape(msg.height, msg.step // 2)
    return arr[:, :msg.width].copy()
