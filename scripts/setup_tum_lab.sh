#!/usr/bin/env bash
# ============================================================
# TUM RGB-D(fr3/walking_xyz) ROS2 실습 환경 자동 생성 스크립트
#   1) ~/datasets/tum 에 데이터셋 다운로드·압축 해제
#   2) ~/robot_ws/src/tum_yolo_lab 패키지 폴더·파일 생성
# 실행: bash setup_tum_lab.sh
# 빌드·실행은 직접 (가이드 참고)
# ============================================================
set -e   # 중간에 에러가 나면 즉시 멈춤 (엉뚱한 상태로 계속 진행 방지)

DATA_ROOT="$HOME/datasets/tum"
SEQ="rgbd_dataset_freiburg3_walking_xyz"
PKG_DIR="$HOME/robot_ws/src/tum_yolo_lab"

echo "=== [1/3] 사전 점검 ==="
if [ ! -d "$HOME/robot_ws/src" ]; then
  echo "~/robot_ws/src 가 없어서 생성함"
  mkdir -p "$HOME/robot_ws/src"
fi
if [ ! -f "$HOME/datasets/models/yolo11n.pt" ]; then
  echo "[경고] ~/datasets/models/yolo11n.pt 가 없음 → COCO 실습 5단계로 모델을 먼저 받아둘 것"
fi

echo "=== [2/3] 데이터셋 준비 ==="
mkdir -p "$DATA_ROOT"
if [ -f "$DATA_ROOT/$SEQ/rgb.txt" ]; then
  echo "이미 있음, 다운로드 건너뜀: $DATA_ROOT/$SEQ"
else
  cd "$DATA_ROOT"
  # -c: 끊겨도 이어받기. 새 주소 실패 시 옛 주소로 재시도
  wget -c -O "$SEQ.tgz" "https://cvg.cit.tum.de/rgbd/dataset/freiburg3/$SEQ.tgz" \
    || wget -c -O "$SEQ.tgz" "https://vision.in.tum.de/rgbd/dataset/freiburg3/$SEQ.tgz"
  echo "압축 해제 중..."
  tar -xzf "$SEQ.tgz"
  rm -f "$SEQ.tgz"
fi
echo "컬러 $(ls "$DATA_ROOT/$SEQ/rgb" | wc -l)장, 깊이 $(ls "$DATA_ROOT/$SEQ/depth" | wc -l)장"

echo "=== [3/3] 패키지 생성: $PKG_DIR ==="
if [ -d "$PKG_DIR" ]; then
  BAK="${PKG_DIR}_bak_$(date +%Y%m%d_%H%M%S)"
  echo "기존 패키지가 있어서 백업함 → $BAK"
  mv "$PKG_DIR" "$BAK"
fi
mkdir -p "$PKG_DIR/resource" "$PKG_DIR/config" "$PKG_DIR/launch" "$PKG_DIR/tum_yolo_lab"
cat > "$PKG_DIR/package.xml" << '__TUM_EOF__'
<?xml version="1.0"?>
<?xml-model href="http://download.ros.org/schema/package_format3.xsd" schematypens="http://www.w3.org/2001/XMLSchema"?>
<package format="3">
  <!-- 패키지 이름·버전·설명·담당자·라이선스 -->
  <name>tum_yolo_lab</name>
  <version>0.0.1</version>
  <description>TUM RGB-D (fr3/walking_xyz) 연속 영상으로 하는 ROS2 감지-판단-행동 실습</description>
  <maintainer email="gmlck@todo.todo">gmlck</maintainer>
  <license>Apache-2.0</license>

  <!-- 이 패키지가 쓰는 ROS2 패키지 (다른 PC에서 무엇을 깔아야 하는지 알려줌) -->
  <depend>rclpy</depend>
  <depend>sensor_msgs</depend>
  <depend>std_msgs</depend>
  <depend>geometry_msgs</depend>
  <exec_depend>launch</exec_depend>
  <exec_depend>launch_ros</exec_depend>

  <export>
    <build_type>ament_python</build_type>
  </export>
</package>
__TUM_EOF__
cat > "$PKG_DIR/setup.cfg" << '__TUM_EOF__'
[develop]
script_dir=$base/lib/tum_yolo_lab
[install]
install_scripts=$base/lib/tum_yolo_lab
__TUM_EOF__
cat > "$PKG_DIR/setup.py" << '__TUM_EOF__'
import os
from glob import glob                        # 폴더 안 파일을 패턴(*.yaml)으로 찾기
from setuptools import find_packages, setup

package_name = 'tum_yolo_lab'

setup(
    name=package_name,
    version='0.0.1',
    packages=find_packages(exclude=['test']),  # 안쪽 tum_yolo_lab/ 파이썬 폴더를 설치
    data_files=[
        # ROS2가 이 패키지를 찾게 하는 표식
        ('share/ament_index/resource_index/packages', ['resource/' + package_name]),
        ('share/' + package_name, ['package.xml']),
        # launch/*.launch.py, config/*.yaml 을 install 폴더로 복사
        (os.path.join('share', package_name, 'launch'), glob('launch/*.launch.py')),
        (os.path.join('share', package_name, 'config'), glob('config/*.yaml')),
    ],
    install_requires=['setuptools'],
    zip_safe=True,
    maintainer='gmlck',
    maintainer_email='gmlck@todo.todo',
    description='TUM RGB-D + YOLO ROS2 실습',
    license='Apache-2.0',
    entry_points={
        'console_scripts': [
            # 형식: '실행이름 = 패키지.파일이름:함수이름'
            'rgbd_publisher = tum_yolo_lab.rgbd_publisher:main',
            'yolo_detector = tum_yolo_lab.yolo_detector:main',
            'decision_node = tum_yolo_lab.decision_node:main',
        ],
    },
)
__TUM_EOF__
cat > "$PKG_DIR/resource/tum_yolo_lab" << '__TUM_EOF__'
__TUM_EOF__
cat > "$PKG_DIR/config/params.yaml" << '__TUM_EOF__'
# 형식: 노드이름 → ros__parameters (밑줄 2개) → 파라미터: 값
rgbd_publisher:
  ros__parameters:
    dataset_dir: "~/datasets/tum/rgbd_dataset_freiburg3_walking_xyz"
    rate: 1.0            # 재생 속도 (1.0 = 실제 촬영 속도 30Hz, 0.5 = 절반 속도)
    loop: true           # 끝나면 처음부터 반복
    max_time_diff: 0.02  # 컬러-깊이 사진을 짝지을 때 허용하는 시간 차 (초)

yolo_detector:
  ros__parameters:
    model_path: "~/datasets/models/yolo11n.pt"
    conf: 0.5

decision_node:
  ros__parameters:
    target_class: "person"
    stop_distance: 1.5    # 이보다 가까우면 정지 (m)
    slow_distance: 2.5    # 이보다 가까우면 감속 (m)
    forward_speed: 0.3    # 평소 속도 (m/s)
    slow_speed: 0.1       # 감속 속도 (m/s)
    depth_scale: 5000.0   # TUM 깊이 값 5000 = 1m
    timeout: 1.0          # 감지 결과가 이 시간(초) 동안 안 오면 안전 정지
__TUM_EOF__
cat > "$PKG_DIR/launch/tum_yolo.launch.py" << '__TUM_EOF__'
import os

from ament_index_python.packages import get_package_share_directory  # 설치된 패키지 폴더 찾기
from launch import LaunchDescription
from launch_ros.actions import Node


def generate_launch_description():
    # install/tum_yolo_lab/share/tum_yolo_lab/config/params.yaml
    params = os.path.join(get_package_share_directory('tum_yolo_lab'), 'config', 'params.yaml')

    # 받는 쪽부터 켜지도록 판단 → 인식 → 카메라 순서로 나열
    return LaunchDescription([
        Node(package='tum_yolo_lab', executable='decision_node',
             name='decision_node', parameters=[params], output='screen'),
        Node(package='tum_yolo_lab', executable='yolo_detector',
             name='yolo_detector', parameters=[params], output='screen'),
        Node(package='tum_yolo_lab', executable='rgbd_publisher',
             name='rgbd_publisher', parameters=[params], output='screen'),
    ])
__TUM_EOF__
cat > "$PKG_DIR/tum_yolo_lab/__init__.py" << '__TUM_EOF__'
__TUM_EOF__
cat > "$PKG_DIR/tum_yolo_lab/tum_dataset.py" << '__TUM_EOF__'
"""TUM RGB-D 데이터셋 목록 파일(rgb.txt, depth.txt)을 읽고 컬러-깊이 사진을 짝짓는 함수 모음

ROS2와 무관한 순수 파이썬이라 따로 테스트하기 쉬움.
"""

import bisect
import os


def read_file_list(path):
    """rgb.txt / depth.txt 읽기 → [(시간초, 파일경로), ...]

    파일 형식 (# 으로 시작하는 줄은 설명):
        1341846313.592026 rgb/1341846313.592026.png
    """
    items = []
    base = os.path.dirname(path)
    with open(path, encoding='utf-8') as f:
        for line in f:
            line = line.strip()
            if not line or line.startswith('#'):
                continue
            stamp, rel = line.split()[:2]
            items.append((float(stamp), os.path.join(base, rel)))
    items.sort()
    return items


def associate(rgb_list, depth_list, max_diff=0.02):
    """컬러 사진마다 시간이 가장 가까운 깊이 사진을 짝지음

    왜 필요한가: Kinect 카메라는 컬러와 깊이를 정확히 같은 순간에 찍지 않음.
                 그래서 시간 차가 max_diff 초 이내인 것끼리 한 쌍으로 묶음.
    반환: [(컬러시간, 컬러경로, 깊이경로), ...]
    """
    depth_times = [t for t, _ in depth_list]
    pairs = []
    for t, rgb_path in rgb_list:
        i = bisect.bisect_left(depth_times, t)          # t 가 들어갈 위치 (정렬된 목록에서 빠르게 찾기)
        best = None
        for j in (i - 1, i):                            # 바로 앞, 바로 뒤 후보 중 더 가까운 것
            if 0 <= j < len(depth_times):
                if best is None or abs(depth_times[j] - t) < abs(depth_times[best] - t):
                    best = j
        if best is not None and abs(depth_times[best] - t) <= max_diff:
            pairs.append((t, rgb_path, depth_list[best][1]))
    return pairs


def load_sequence(dataset_dir, max_diff=0.02):
    """데이터셋 폴더 → 짝지어진 프레임 목록"""
    rgb_txt = os.path.join(dataset_dir, 'rgb.txt')
    depth_txt = os.path.join(dataset_dir, 'depth.txt')
    for p in (rgb_txt, depth_txt):
        if not os.path.isfile(p):
            raise FileNotFoundError(f'파일이 없음: {p}')
    return associate(read_file_list(rgb_txt), read_file_list(depth_txt), max_diff)
__TUM_EOF__
cat > "$PKG_DIR/tum_yolo_lab/image_utils.py" << '__TUM_EOF__'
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
__TUM_EOF__
cat > "$PKG_DIR/tum_yolo_lab/rgbd_publisher.py" << '__TUM_EOF__'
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
__TUM_EOF__
cat > "$PKG_DIR/tum_yolo_lab/yolo_detector.py" << '__TUM_EOF__'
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
__TUM_EOF__
cat > "$PKG_DIR/tum_yolo_lab/decision_node.py" << '__TUM_EOF__'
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
__TUM_EOF__

echo ""
echo "=== 완료 ==="
find "$PKG_DIR" -type f | sort
echo ""
echo "다음: cd ~/robot_ws && colcon build --symlink-install --packages-select tum_yolo_lab"
