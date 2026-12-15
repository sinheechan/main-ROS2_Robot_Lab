# COCO + YOLO로 만드는 ROS2 첫 로봇 파이프라인 실습 교본 (최종)

> 환경: WSL Ubuntu 26.04 (resolute) + ROS2 Lyrical + VS Code
> 표기: `# [무엇]` 이 명령이 하는 일 / `# [왜]` 이 명령을 치는 이유 / `# [확인]` 성공 판별법
> 전제: 컴퓨터를 켜고 Ubuntu 터미널을 연 상태
> 검증: 2026-12-15 실제 환경(Python 3.14)에서 끝까지 동작 확인. 중간에 난 에러와 해결은 16번에 정리

**명령 입력 규칙**: 명령은 **한 줄씩** 붙여넣고 Enter. 여러 줄을 `\`로 이은 명령은 붙여넣기 중에 끊겨서 엉뚱하게 실행될 수 있어서, 이 교본은 전부 한 줄 명령으로 씀

---

## 0. 무엇을 만드나 (먼저 그림부터)

실제 로봇이나 카메라는 없으니까, **사진 폴더를 카메라 대신** 쓰고 **모터 대신 속도 명령 값**을 확인해.

```
[사진 폴더]                                                     
    │                                                           
    ▼                                                           
① image_publisher  ──/image_raw──▶  ② yolo_detector  ──/detections──▶  ③ decision_node  ──/cmd_vel──▶ (로봇 바퀴)
   "카메라 역할"         사진          "눈 역할"           감지 결과        "뇌 역할"         속도 명령
   사진을 1장씩 발행                    YOLO로 물체 인식                     사람 있으면 정지
                                     └──/image_annotated──▶ 박스 그린 사진 (화면 확인용)
```

| 노드 | 실제 로봇이라면 | 이 실습에서 |
|------|----------------|-------------|
| image_publisher | 카메라 드라이버 | COCO 사진을 1초에 1장 발행 |
| yolo_detector | 인식 AI | 사진에서 사람·차 등을 찾아 결과 발행 |
| decision_node | 판단 로직 | 사람이 보이면 정지, 없으면 전진 명령 발행 |

**배우는 것**: 노드 만들기, 토픽 발행/구독, 파라미터, 런치 파일, 빌드, 디버깅 명령

---

## 1. 폴더 구성 (완성 모습)

```
~/                                   ← 홈 폴더 (/home/gmlck)
├── datasets/                        ← 데이터와 모델은 워크스페이스 "밖"에 둠
│   ├── coco/
│   │   ├── val2017/                 ← COCO 원본 사진 5,000장
│   │   ├── sample/                  ← 실습용으로 골라낸 50장
│   │   └── annotations/             ← (선택) 정답 라벨
│   └── models/
│       └── yolo11n.pt               ← YOLO 모델 가중치 파일
│
└── robot_ws/                        ← ROS2 워크스페이스 (이미 만들어 둔 것)
    ├── .vscode/tasks.json           ← (이미 있음) 빌드 버튼
    ├── src/
    │   └── coco_yolo_lab/           ← 이번에 만들 패키지
    │       ├── package.xml          ← 패키지 이름·의존성 명세
    │       ├── setup.py             ← 파이썬 패키지 설치 설정 (실행 파일 등록)
    │       ├── setup.cfg            ← 설치 경로 설정 (자동 생성, 안 건드림)
    │       ├── resource/coco_yolo_lab  ← ROS2가 패키지를 찾는 표식 (자동 생성)
    │       ├── config/params.yaml   ← 파라미터 값 모음
    │       ├── launch/coco_yolo.launch.py  ← 노드 3개 한 번에 실행
    │       └── coco_yolo_lab/       ← 실제 파이썬 코드 폴더 (패키지명과 같은 이름)
    │           ├── __init__.py
    │           ├── image_publisher.py
    │           ├── yolo_detector.py
    │           └── decision_node.py
    ├── build/  install/  log/       ← 빌드하면 자동 생성
```

**왜 이렇게 나누나**
- **데이터를 워크스페이스 밖에 두는 이유**: 사진 5,000장(1GB)을 `src` 안에 두면 빌드·Git 관리가 무거워지고, 다른 패키지에서 같이 쓰기 어려움. 코드와 데이터는 분리하는 게 원칙
- **`coco_yolo_lab` 폴더가 두 번 나오는 이유**: 바깥은 "ROS2 패키지 폴더", 안쪽은 "파이썬 모듈 폴더". 파이썬 규칙상 `import coco_yolo_lab`이 되려면 안쪽 폴더 이름이 패키지명과 같아야 함

---

## 2. 현재 상태 점검 (ROS2가 깔려 있나)

**목적**: 이어서 할 작업이 전부 ROS2·Python·colcon에 의존하니까, 시작 전에 하나라도 빠졌는지 확인.

```bash
# [무엇] Ubuntu 버전 확인
# [왜]   ROS2 배포판은 Ubuntu 버전과 짝이 맞아야 함 (26.04 ↔ Lyrical)
lsb_release -a
# [확인] Release: 26.04 / Codename: resolute
```
```bash
# [무엇] ROS2 환경이 터미널에 적용됐는지 확인
# [왜]   .bashrc에 source를 넣어뒀다면 터미널을 켜자마자 잡혀 있어야 함
printenv ROS_DISTRO
# [확인] lyrical 이 출력되면 정상
#        아무것도 안 나오면 → source /opt/ros/lyrical/setup.bash 실행 후 다시 확인
```
```bash
# [무엇] ros2 명령이 실제로 동작하는지 확인
ros2 --help
# [확인] Commands 목록(run, topic, node...)이 나오면 정상
```
```bash
# [무엇] ROS2 설치·환경 문제를 자동 진단
# [왜]   네트워크, 패키지 버전 등 눈에 안 보이는 문제를 미리 찾음
ros2 doctor
# [확인] 마지막에 "All N checks passed"류 메시지면 정상. 경고(WARNING)는 대부분 무시해도 됨
```
```bash
# [무엇] 파이썬 버전과 빌드 도구 확인
python3 --version          # [확인] Python 3.x 출력
colcon version-check 2>/dev/null | head -3   # [확인] colcon 관련 출력이 나오면 설치됨
```
```bash
# [무엇] 기존 워크스페이스가 있는지 확인
ls ~/robot_ws
# [확인] build  install  log  src (그리고 .vscode는 숨김 폴더라 ls -a 로 보임)
#        없으면 → mkdir -p ~/robot_ws/src 로 생성
```

---

## 3. 필요한 프로그램 설치

### 3-1. ROS2 쪽 부품 (apt)
```bash
# [무엇] 패키지 목록 갱신
sudo apt update

# [무엇] 이번 실습에 필요한 ROS2 부품 설치
#   ros-lyrical-cv-bridge      : OpenCV 이미지 ↔ ROS2 이미지 메시지 변환기
#   ros-lyrical-rqt-image-view : 토픽으로 흐르는 이미지를 화면에 띄우는 도구
#   python3-opencv             : 사진 파일을 읽는 라이브러리
#   unzip                      : COCO zip 파일 압축 해제
# [왜] ROS2는 이미지를 자기 전용 형식(sensor_msgs/Image)으로 주고받아서,
#      OpenCV로 읽은 사진을 그 형식으로 바꿔주는 cv_bridge가 꼭 필요
sudo apt install -y ros-lyrical-cv-bridge ros-lyrical-rqt-image-view python3-opencv unzip
# [확인] 에러 없이 끝나면 정상. "Unable to locate package"면 배포판 이름(lyrical) 확인
```

### 3-2. YOLO (pip)
```bash
# [무엇] pip로 설치한 명령(yolo 등)을 터미널이 찾을 수 있게 경로 추가
# [왜]   --user 로 설치한 프로그램은 ~/.local/bin 에 들어가는데, 기본 경로에 없을 수 있음
echo 'export PATH=$HOME/.local/bin:$PATH' >> ~/.bashrc
source ~/.bashrc
```
```bash
# [무엇] PyTorch CPU 버전 먼저 설치
#   --user                   : 시스템이 아니라 내 계정 폴더(~/.local)에 설치
#   --break-system-packages  : Ubuntu 24.04 이후 시스템 파이썬에 pip 설치를 막는 보호장치를 해제
#   --index-url .../cpu      : GPU용(수 GB) 대신 CPU용(가벼움) 버전을 받음
# [왜] ROS2 노드는 시스템 파이썬(/usr/bin/python3)으로 실행돼서, 가상환경(venv)에 깔면
#      ros2 run 이 라이브러리를 못 찾음. 그래서 내 계정 영역에 설치하는 방식을 씀
#      WSL에 GPU 설정이 안 돼 있다는 가정이라 CPU 버전 사용
pip3 install --user --break-system-packages torch torchvision --index-url https://download.pytorch.org/whl/cpu
```
```bash
# [무엇] YOLO 라이브러리(ultralytics) 설치
# [왜]   사전학습된 YOLO 모델을 불러와 추론하는 가장 쉬운 라이브러리
pip3 install --user --break-system-packages ultralytics
```
```bash
# [무엇] pip로 같이 깔린 OpenCV를 4버전으로 고정
# [왜]   ultralytics가 OpenCV 5.x를 깔면 ROS2의 cv_bridge가 사진 형식을 못 알아봐서
#        노드 실행 시 'KeyError: 16' 에러가 남 (실제로 겪은 문제)
pip3 install --user --break-system-packages "opencv-python<5"

# [확인] 4.x.x 가 나와야 함
python3 -c "import cv2; print(cv2.__file__, cv2.__version__)"
```
- 4버전 설치가 실패하면 → 16번의 "cv_bridge 대체 방법" 사용
```bash
# [무엇] 필요한 라이브러리가 전부 import 되는지 한 번에 확인
# [왜]   pip 패키지가 시스템 numpy/OpenCV를 바꿔서 cv_bridge가 깨지는 경우가 있어 미리 점검
python3 -c "import torch, ultralytics, cv2, numpy, cv_bridge; print('torch', torch.__version__, '| numpy', numpy.__version__, '| OK')"
# [확인] 마지막에 OK 가 나오면 정상
#        에러가 나면 → 맨 아래 '문제 해결' 표 참고
```
- Ubuntu 26.04 기본 파이썬은 3.14이고, 이 버전에서 torch·ultralytics 설치가 되는 것까지 확인함

---

## 4. 데이터셋 준비

### 4-1. 데이터 폴더 만들기
```bash
# [무엇] 데이터·모델용 폴더를 한 번에 생성 (-p = 중간 폴더까지)
# [왜]   코드(robot_ws)와 데이터를 분리해서 관리
mkdir -p ~/datasets/coco ~/datasets/models

# [무엇] COCO 폴더로 이동
cd ~/datasets/coco
```

### 4-2. COCO val2017 다운로드
```bash
# [무엇] 2017 Val images (약 1GB, 5,000장) 다운로드
# [왜]   라벨이 있는 작은 검증 세트라 YOLO 테스트에 딱 맞음
wget http://images.cocodataset.org/zips/val2017.zip

# [무엇] 압축 해제 → val2017/ 폴더 생성
#   -q : 파일 목록을 화면에 다 찍지 않음 (5,000줄이 쏟아지는 것 방지)
unzip -q val2017.zip

# [무엇] 압축 파일 삭제 (용량 확보)
rm val2017.zip

# [확인] 사진 개수 세기
ls val2017 | wc -l
# → 5000
```
```bash
# (선택) 정답 라벨 다운로드 — YOLO 결과를 정답과 비교하는 다음 단계에서 사용
wget http://images.cocodataset.org/annotations/annotations_trainval2017.zip
unzip -q annotations_trainval2017.zip    # → annotations/ 폴더 생성
rm annotations_trainval2017.zip
```

### 4-3. 실습용 샘플 50장 골라내기
```bash
# [무엇] sample 폴더를 만들고 val2017 앞쪽 50장만 복사
#   ls ... | head -50        : 파일 목록 중 앞의 50개만
#   xargs -I{} cp ...        : 그 50개를 하나씩 cp 명령에 넣어 복사
# [왜] CPU로 YOLO를 돌리면 느려서, 처음엔 적은 장수로 빠르게 확인하는 게 좋음
mkdir -p ~/datasets/coco/sample
ls ~/datasets/coco/val2017 | head -50 | xargs -I{} cp ~/datasets/coco/val2017/{} ~/datasets/coco/sample/

# [확인]
ls ~/datasets/coco/sample | wc -l
# → 50
```

---

## 5. YOLO 단독 테스트 (ROS2 없이)

**왜 먼저 하나**: 문제가 생겼을 때 "YOLO 문제인지 ROS2 문제인지" 헷갈리지 않으려고. **부품을 하나씩 확인하고 조립**하는 게 디버깅의 기본.

```bash
# [무엇] 모델 폴더로 이동
cd ~/datasets/models

# [무엇] YOLO11 nano 모델 가중치 다운로드 (처음 한 번만, 수 MB)
#   n = nano : 가장 작고 빠른 모델 (CPU용으로 적합)
# [왜] YOLO('파일명')을 처음 호출하면 현재 폴더에 가중치 파일을 자동으로 내려받음
python3 -c "from ultralytics import YOLO; YOLO('yolo11n.pt')"

# [확인]
ls ~/datasets/models
# → yolo11n.pt
```
```bash
# [무엇] 사진 1장에 YOLO를 돌려서 결과 확인
#   000000000139.jpg : val2017의 첫 번째 사진 (거실에 사람·TV 등이 있음)
yolo predict model=$HOME/datasets/models/yolo11n.pt source=$HOME/datasets/coco/sample/000000000139.jpg

# [확인] 터미널에 "1 person, 1 tv, ..." 같은 감지 결과가 나오고
#        runs/detect/predict/ 폴더에 박스를 그린 사진이 저장됨
#        → Windows 탐색기 주소창에 \\wsl$\Ubuntu\home\gmlck\datasets\models\runs 입력하면 사진 확인 가능
```
- 확인 안 됨: ultralytics 버전에 따라 기본 모델명이 바뀔 수 있음 (yolo11n.pt를 못 받으면 `yolov8n.pt`로 시도)

---

## 6. ROS2 패키지 만들기

### 6-1. 패키지 생성
```bash
# [무엇] 워크스페이스의 src 폴더로 이동
# [왜]   패키지는 반드시 src 안에 만들어야 colcon이 찾아서 빌드함
cd ~/robot_ws/src

# [무엇] 파이썬 패키지 뼈대 자동 생성
#   --build-type ament_python : 파이썬용 빌드 방식 (C++이면 ament_cmake)
#   --dependencies ...        : 이 패키지가 쓰는 다른 ROS2 패키지를 package.xml에 자동 기록
#       rclpy          : 파이썬으로 노드를 만드는 ROS2 라이브러리
#       sensor_msgs    : 이미지 메시지 형식(Image)
#       std_msgs       : 문자열 메시지 형식(String)
#       geometry_msgs  : 속도 명령 메시지 형식(Twist)
#       cv_bridge      : OpenCV ↔ ROS 이미지 변환
#   coco_yolo_lab : 패키지 이름 (소문자 + 밑줄만 사용)
#   [주의] 패키지 이름을 반드시 맨 앞에 둘 것
#          --dependencies 는 뒤에 오는 단어를 전부 의존성으로 먹어버려서,
#          이름을 맨 뒤에 두면 "package_name is required" 에러가 남
ros2 pkg create coco_yolo_lab --build-type ament_python --dependencies rclpy sensor_msgs std_msgs geometry_msgs cv_bridge
# [확인] "creating ./coco_yolo_lab/..." 줄이 여러 개 나오면 성공
```

### 6-2. 생성된 파일 살펴보기
```bash
# [무엇] 패키지 안의 파일 구조 보기
cd ~/robot_ws/src/coco_yolo_lab
ls -R
```
| 파일 | 역할 | 이번에 수정? |
|------|------|-------------|
| `package.xml` | 패키지 이름·버전·의존성 명세서 | 확인만 |
| `setup.py` | 파이썬 코드 설치 방법, **실행 파일 등록** | 수정 |
| `setup.cfg` | 실행 파일 설치 위치 | 안 건드림 |
| `resource/coco_yolo_lab` | 빈 파일. ROS2가 "이 패키지 있음"을 알아보는 표식 | 안 건드림 |
| `coco_yolo_lab/__init__.py` | 이 폴더가 파이썬 모듈임을 표시 | 안 건드림 |
| `test/` | 코드 스타일 검사용 테스트 | 안 건드림 |

### 6-3. 추가 폴더·빈 파일 만들기
```bash
# [무엇] 런치 파일과 파라미터 파일을 넣을 폴더 생성
mkdir -p launch config

# [무엇] 바깥쪽(패키지 폴더)에 설정·런치 빈 파일 생성 (touch = 빈 파일 만들기)
# [주의] config, launch 는 package.xml 과 같은 위치. 안쪽 파이썬 폴더에 만들면 setup.py가 못 찾음
touch config/params.yaml launch/coco_yolo.launch.py

# [무엇] 안쪽 파이썬 폴더에 노드 코드 빈 파일 3개 생성
touch coco_yolo_lab/image_publisher.py coco_yolo_lab/yolo_detector.py coco_yolo_lab/decision_node.py

# [확인] 위치가 맞는지
ls ~/robot_ws/src/coco_yolo_lab
# → config  coco_yolo_lab  launch  package.xml  resource  setup.cfg  setup.py  test

# [무엇] VS Code로 워크스페이스 열기 (이후 파일 편집은 VS Code에서)
cd ~/robot_ws
code .
```

---

## 7. 노드 ① image_publisher.py (카메라 역할)

**하는 일**: 사진 폴더에서 사진을 1장씩 읽어 `/image_raw` 토픽으로 발행.
VS Code 탐색기에서 `src/coco_yolo_lab/coco_yolo_lab/image_publisher.py`를 열고 붙여넣기.

```python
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
```

---

## 8. 노드 ② yolo_detector.py (눈 역할)

**하는 일**: `/image_raw`를 구독 → YOLO로 물체 인식 → 결과를 `/detections`(글자)와 `/image_annotated`(박스 그린 사진)로 발행.

```python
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
```

---

## 9. 노드 ③ decision_node.py (뇌 역할)

**하는 일**: `/detections`를 구독 → "목표 물체(기본: 사람)가 있으면 정지, 없으면 전진" 판단 → `/cmd_vel`로 속도 명령 발행.

```python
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
```
- 참고: 실제 로봇이라면 "감지 결과가 일정 시간 안 들어오면 정지"하는 안전장치(타임아웃)를 꼭 추가함. 입문 실습이라 생략

---

## 10. 설정 파일 채우기

### 10-1. setup.py (실행 파일 등록) — 전체를 아래 내용으로 교체
**위치**: `~/robot_ws/src/coco_yolo_lab/setup.py` (package.xml 옆, **바깥쪽**). 안쪽 파이썬 폴더에 setup.py를 새로 만들면 안 됨
**왜**: 여기 등록해야 `ros2 run coco_yolo_lab image_publisher`처럼 이름으로 실행 가능. 런치·설정 파일도 여기 적어야 install 폴더로 복사됨.

```python
import os
from glob import glob                        # 폴더 안 파일을 패턴(*.yaml)으로 찾기
from setuptools import find_packages, setup

package_name = 'coco_yolo_lab'

setup(
    name=package_name,
    version='0.0.1',
    packages=find_packages(exclude=['test']),  # 안쪽 coco_yolo_lab/ 파이썬 폴더를 찾아 설치
    data_files=[
        # ROS2가 이 패키지를 찾을 수 있게 하는 표식 (자동 생성 내용)
        ('share/ament_index/resource_index/packages', ['resource/' + package_name]),
        ('share/' + package_name, ['package.xml']),
        # launch/*.launch.py → install/.../share/coco_yolo_lab/launch/
        (os.path.join('share', package_name, 'launch'), glob('launch/*.launch.py')),
        # config/*.yaml → install/.../share/coco_yolo_lab/config/
        (os.path.join('share', package_name, 'config'), glob('config/*.yaml')),
    ],
    install_requires=['setuptools'],
    zip_safe=True,
    maintainer='gmlck',
    maintainer_email='gmlck@todo.todo',
    description='COCO + YOLO ROS2 실습',
    license='Apache-2.0',
    entry_points={
        'console_scripts': [
            # 형식: '실행이름 = 패키지.파일이름:함수이름'
            'image_publisher = coco_yolo_lab.image_publisher:main',
            'yolo_detector = coco_yolo_lab.yolo_detector:main',
            'decision_node = coco_yolo_lab.decision_node:main',
        ],
    },
)
```

- `glob('launch/...')`는 setup.py가 있는 폴더 기준으로 찾음 → launch, config 폴더가 setup.py와 같은 위치에 있어야 함
- 수정 후 반드시 저장(Ctrl+S)하고 재빌드

### 10-2. package.xml — 확인만
```xml
<!-- ros2 pkg create 의 --dependencies 덕분에 아래 줄들이 이미 들어 있어야 함 -->
<depend>rclpy</depend>
<depend>sensor_msgs</depend>
<depend>std_msgs</depend>
<depend>geometry_msgs</depend>
<depend>cv_bridge</depend>
```
- 왜 확인하나: 다른 PC에서 이 패키지를 받을 때 "무엇을 먼저 깔아야 하는지"를 이 파일이 알려줌
- ultralytics는 ROS 패키지가 아니라 pip로 깔아서 여기엔 안 적음

### 10-3. config/params.yaml (파라미터 모음)
**왜**: 값들을 코드 밖 파일 한 곳에 모아두면, 실험할 때 이 파일만 고쳐서 재실행하면 됨.

```yaml
# 형식: 노드이름 → ros__parameters (밑줄 2개) → 파라미터: 값
image_publisher:
  ros__parameters:
    image_dir: "~/datasets/coco/sample"   # 코드에서 expanduser로 ~ 를 풀어줌
    fps: 1.0                              # CPU 추론 속도를 고려해 1장/초
    loop: true

yolo_detector:
  ros__parameters:
    model_path: "~/datasets/models/yolo11n.pt"
    conf: 0.5

decision_node:
  ros__parameters:
    target_class: "person"
    forward_speed: 0.2
```

### 10-4. launch/coco_yolo.launch.py (한 번에 실행)
**왜**: 노드 3개를 터미널 3개에서 따로 켜는 대신, 명령 한 줄로 파라미터까지 적용해서 실행.

```python
import os

from ament_index_python.packages import get_package_share_directory  # 설치된 패키지 폴더 찾기
from launch import LaunchDescription
from launch_ros.actions import Node


def generate_launch_description():
    # install/coco_yolo_lab/share/coco_yolo_lab/config/params.yaml 경로 계산
    # 왜 src 경로를 직접 안 쓰나: 실행은 install 폴더 기준이라, 다른 PC에서도 경로가 맞도록
    params = os.path.join(
        get_package_share_directory('coco_yolo_lab'), 'config', 'params.yaml'
    )

    return LaunchDescription([
        # Node(패키지, 실행이름, 노드이름, 파라미터파일, 로그를 화면에 출력)
        Node(package='coco_yolo_lab', executable='decision_node',
             name='decision_node', parameters=[params], output='screen'),
        Node(package='coco_yolo_lab', executable='yolo_detector',
             name='yolo_detector', parameters=[params], output='screen'),
        Node(package='coco_yolo_lab', executable='image_publisher',
             name='image_publisher', parameters=[params], output='screen'),
    ])
```
- `name=`은 params.yaml의 최상위 이름(`image_publisher:` 등)과 같아야 파라미터가 적용됨

---

## 11. 빌드

```bash
# [무엇] 워크스페이스 최상위로 이동
cd ~/robot_ws

# [무엇] 이 패키지만 빌드
#   --packages-select : 지정한 패키지만 빌드 (전체 빌드보다 빠름)
#   --symlink-install : 파이썬 코드 수정 시 재빌드 없이 반영
colcon build --symlink-install --packages-select coco_yolo_lab
# [확인] Summary: 1 package finished

# [무엇] 방금 빌드한 패키지를 현재 터미널에 등록
# [왜]   이걸 안 하면 ros2 run 이 coco_yolo_lab 을 못 찾음 (터미널마다 필요, .bashrc에 넣어뒀으면 새 터미널은 자동)
source install/setup.bash

# [확인] 실행 파일 3개가 등록됐는지
ros2 pkg executables coco_yolo_lab
# → coco_yolo_lab decision_node
#   coco_yolo_lab image_publisher
#   coco_yolo_lab yolo_detector
```
- VS Code 빌드 버튼(`Tasks: Run Build Task`)으로 빌드해도 됨
- **다시 빌드가 필요한 경우**: setup.py·package.xml 수정, 런치·설정 파일 **새로 추가** / 파이썬 코드 내용만 고친 건 재빌드 불필요

---

## 12. 실행 1단계: 노드를 하나씩 켜보기 (터미널 3개)

**왜 하나씩 먼저**: 어느 노드에서 에러가 나는지 바로 보임. 켜는 순서는 **받는 쪽부터** (보내는 쪽을 먼저 켜면 앞쪽 메시지를 놓침).

```bash
# ── 터미널 1 : 판단 노드 ──
source ~/robot_ws/install/setup.bash
ros2 run coco_yolo_lab decision_node
# [확인] '판단 기준: "person" 보이면 정지...' 로그 후 대기
```
```bash
# ── 터미널 2 : YOLO 노드 ──
source ~/robot_ws/install/setup.bash
ros2 run coco_yolo_lab yolo_detector
# [확인] '준비 완료, /image_raw 기다리는 중'
```
```bash
# ── 터미널 3 : 사진 발행 노드 ──
source ~/robot_ws/install/setup.bash
# --ros-args -p 이름:=값 : 실행할 때 파라미터 값 지정 (여기선 이렇게 넣고, 런치에선 yaml로 넣음)
ros2 run coco_yolo_lab image_publisher --ros-args -p fps:=1.0
# [확인] 터미널 3: '[1/50] 발행: 000000000139.jpg'
#        터미널 2: '감지 N개: person, tv, ...'
#        터미널 1: 'person 감지 → 정지' 또는 'person 없음 → 전진 0.2 m/s'
```
- 세 터미널 모두 `Ctrl+C`로 종료

---

## 13. 실행 2단계: 런치 파일로 한 번에

```bash
# [무엇] 런치 파일로 노드 3개를 params.yaml 값으로 동시 실행
ros2 launch coco_yolo_lab coco_yolo.launch.py
# [확인] 한 터미널에 [image_publisher-3] [yolo_detector-2] [decision_node-1] 로그가 섞여서 나옴
```

---

## 14. 동작 확인 (실행 중에 다른 터미널에서)

```bash
ros2 node list
# [무엇] 실행 중인 노드 → /decision_node /image_publisher /yolo_detector

ros2 topic list
# [무엇] 토픽 목록 → /cmd_vel /detections /image_annotated /image_raw ...

ros2 topic hz /image_raw
# [무엇] 토픽이 1초에 몇 번 오는지 → 약 1.0 (Ctrl+C로 종료)

ros2 topic echo /detections
# [무엇] 감지 결과 원문 → data: '[{"class": "person", "conf": 0.87, "bbox": [...]}]'

ros2 topic echo /cmd_vel
# [무엇] 로봇에 보내는 속도 명령 → linear: x: 0.0 (정지) 또는 0.2 (전진)

ros2 param get /decision_node target_class
# [무엇] 현재 파라미터 값 확인 → String value is: person
```
```bash
# [무엇] 박스 그린 사진을 화면에 띄우기
# [왜]   YOLO가 실제로 뭘 찾았는지 눈으로 확인
ros2 run rqt_image_view rqt_image_view /image_annotated
```
```bash
# [무엇] 노드와 토픽 연결 관계를 그래프로 보기
# [왜]   0번에서 그린 구조가 실제로 그렇게 연결됐는지 확인
rqt_graph
```
- 확인 안 됨: rqt 창은 Windows 11의 WSLg가 있어야 뜸. 안 뜨면 `ros2 topic echo`로 확인

---

## 15. 실험 과제 (직접 바꿔보기)

| 과제 | 방법 | 관찰할 것 |
|------|------|----------|
| 판단 대상 바꾸기 | 실행 중에 `ros2 param set /decision_node target_class car` | 이제 차가 보일 때만 정지 |
| 신뢰도 기준 바꾸기 | params.yaml에서 `conf: 0.25` → 재실행 | 감지 개수가 늘고 오탐도 늘어남 |
| 속도 바꾸기 | params.yaml에서 `fps: 2.0` | `ros2 topic hz`로 처리 속도 확인, CPU가 못 따라가면 지연 |
| 사진 늘리기 | `image_dir: "~/datasets/coco/val2017"` | 5,000장 전체로 테스트 |
| 판단 로직 확장 | decision_node에 "사람이 박스 면적 30% 이상이면 정지, 작으면 감속" 추가 | bbox로 거리 흉내 내기 |

- params.yaml은 symlink-install이라 수정 후 **런치만 다시 실행**하면 반영됨 (확인 안 됨: 반영 안 되면 재빌드)

---

## 16. 문제 해결

### 16-1. 이 실습에서 실제로 겪은 에러

| 증상 | 원인 | 해결 |
|------|------|------|
| `ros2 pkg create: error: ... required: package_name` | `--dependencies`가 뒤의 단어를 전부 의존성으로 가져가서 맨 끝의 패키지 이름까지 먹음 | 패키지 이름을 **맨 앞**에: `ros2 pkg create coco_yolo_lab --build-type ...` |
| `cd: coco_yolo_lab: No such file` 후 `touch` 실패 | 패키지 생성이 실패한 채로 다음 명령 진행 → 폴더가 `src` 바로 아래에 잘못 생김 | `src`에 생긴 `launch`, `config`, `.py` 파일 삭제 후 다시 생성 |
| 여러 줄 명령이 중간에 끊김 | `\`로 이은 명령을 붙여넣을 때 줄이 깨짐 | 한 줄 명령으로 하나씩 실행 |
| `ros2 pkg executables` 결과가 빈 화면 | setup.py에 `entry_points` 미등록 | 10-1 전체본으로 교체 후 재빌드 |
| setup.py를 고쳤는데 반영 안 됨 | 안쪽 파이썬 폴더에 setup.py를 새로 만들어 고침, `config`·`launch`도 안쪽에 있음 | `mv coco_yolo_lab/config coco_yolo_lab/launch .` → `rm coco_yolo_lab/setup.py` → 바깥 setup.py 수정 |
| `KeyError: 16` (cv_bridge, cv2_to_imgmsg) | pip OpenCV 5.x와 ROS2 cv_bridge 불일치 (`~/.local/.../cv2` 5.1.0 확인됨) | `pip3 install --user --break-system-packages "opencv-python<5"` 또는 16-3 대체 방법 |
| `'RcutilsLogger' object has no attribute 'warn'` | Lyrical에서 `warn()` 제거됨 | `get_logger().warning(...)`으로 변경 |
| 라이선스 `[WARNING]: Unknown license` | package.xml 라이선스가 TODO | 무시 가능. `Apache-2.0`으로 바꾸면 사라짐 |

### 16-2. 그 밖에 자주 나는 문제

| 증상 | 원인 | 해결 |
|------|------|------|
| `Package 'coco_yolo_lab' not found` | 빌드 후 source 안 함 | `source ~/robot_ws/install/setup.bash` |
| `ModuleNotFoundError: ultralytics` | pip 설치 위치를 시스템 파이썬이 못 찾음 | 3-2의 `--user` 설치 다시 |
| `사진 폴더가 없음` / `모델 파일이 없음` | 경로 오타 또는 다운로드 누락 | `ls ~/datasets/coco/sample`, `ls ~/datasets/models` |
| 감지가 너무 느림 | CPU 추론 | fps를 0.5로 낮춤 |
| 런치에서 파라미터가 안 먹음 | 런치 `name=`과 yaml 최상위 이름 불일치 | 두 이름을 똑같이 |
| 새로 만든 런치·yaml·py 파일을 못 찾음 | 파일 추가 후 재빌드 안 함 | `colcon build` 다시 |
| rqt 창이 안 뜸 | WSLg 미지원 | `ros2 topic echo`로 대체 |

### 16-3. cv_bridge 대체 방법 (OpenCV 버전을 못 바꿀 때)
**왜**: 사진 배열을 ROS2 Image 메시지로 바꾸는 건 가로·세로·바이트만 채우면 돼서 직접 짤 수 있음. OpenCV 버전과 무관하게 동작.

새 파일 `src/coco_yolo_lab/coco_yolo_lab/image_utils.py`:
```python
"""OpenCV 사진 배열 <-> ROS2 Image 메시지 변환 (cv_bridge 대체)"""

import numpy as np
from sensor_msgs.msg import Image


def cv2_to_imgmsg(frame):
    """OpenCV BGR 사진 → ROS2 Image 메시지"""
    frame = np.ascontiguousarray(frame, dtype=np.uint8)  # 메모리를 한 줄로 정렬
    msg = Image()
    msg.height, msg.width = frame.shape[:2]   # 세로, 가로 픽셀 수
    msg.encoding = 'bgr8'                     # 색 순서: 파랑-초록-빨강, 각 8비트
    msg.is_bigendian = 0
    msg.step = msg.width * 3                  # 한 줄의 바이트 수
    msg.data = frame.tobytes()                # 사진 전체를 바이트로
    return msg


def imgmsg_to_cv2(msg):
    """ROS2 Image 메시지(bgr8) → OpenCV BGR 사진"""
    if msg.encoding != 'bgr8':
        raise ValueError(f'bgr8만 지원함: {msg.encoding}')
    arr = np.frombuffer(msg.data, dtype=np.uint8).reshape(msg.height, msg.step)
    # copy(): frombuffer 결과는 읽기 전용이라 수정 가능한 복사본 생성
    return arr[:, :msg.width * 3].reshape(msg.height, msg.width, 3).copy()
```
노드 수정:
- 두 노드의 `from cv_bridge import CvBridge` → `from coco_yolo_lab.image_utils import cv2_to_imgmsg, imgmsg_to_cv2`
- `self.bridge = CvBridge()` 줄 삭제
- `self.bridge.cv2_to_imgmsg(x, encoding='bgr8')` → `cv2_to_imgmsg(x)`
- `self.bridge.imgmsg_to_cv2(msg, desired_encoding='bgr8')` → `imgmsg_to_cv2(msg)`
- 새 파일을 추가했으니 재빌드

---

## 17. 체크리스트

- [ ] `printenv ROS_DISTRO` → lyrical
- [ ] `python3 -c "import torch, ultralytics, cv2, numpy, cv_bridge"` 성공
- [ ] `~/datasets/coco/sample` 50장, `~/datasets/models/yolo11n.pt` 존재
- [ ] `yolo predict`로 단독 테스트 성공
- [ ] `colcon build` → `Summary: 1 package finished`
- [ ] `ros2 pkg executables coco_yolo_lab` → 3개 출력
- [ ] 노드 3개 개별 실행 성공
- [ ] 런치 파일로 한 번에 실행 성공
- [ ] `ros2 topic echo /cmd_vel`에서 0.0 / 0.2가 번갈아 나옴
- [ ] 실험 과제 1개 이상 해보기

## 18. 다음 단계

1. **정답 비교**: annotations의 `instances_val2017.json`을 읽어 YOLO 결과와 비교하는 평가 노드 만들기
2. **시뮬레이터 연결**: Gazebo의 가상 로봇에 `/cmd_vel`을 그대로 연결해서 실제로 멈추고 움직이는 것 확인
3. **전용 메시지**: String(JSON) 대신 `vision_msgs/Detection2DArray` 같은 표준 감지 메시지로 바꾸기
