# TUM RGB-D 연속 영상으로 하는 ROS2 실습 가이드

> 데이터: TUM RGB-D `fr3/walking_xyz`. 사무실에서 카메라 한 대로 약 29초간 30Hz로 연속 촬영한 영상이고, 두 사람이 걸어 다니며 컬러와 깊이(거리) 영상이 함께 들어 있음
> 환경: WSL Ubuntu 26.04 + ROS2 Lyrical (COCO 실습을 끝낸 상태 기준)
> 데이터셋 링크: [소개](https://cvg.cit.tum.de/data/datasets/rgbd-dataset) · [다운로드 페이지](https://cvg.cit.tum.de/data/datasets/rgbd-dataset/download) · [파일 형식](https://cvg.cit.tum.de/data/datasets/rgbd-dataset/file_formats) · [tgz 직접 받기](https://cvg.cit.tum.de/rgbd/dataset/freiburg3/rgbd_dataset_freiburg3_walking_xyz.tgz) (CC BY 4.0)
> 코드: [`src/tum_yolo_lab`](../src/tum_yolo_lab) · 설치 스크립트: [`scripts/setup_tum_lab.sh`](../scripts/setup_tum_lab.sh)
> 명령은 **한 줄씩** 붙여넣고 Enter

---

## 0. COCO 실습과 뭐가 다른가

| 항목 | COCO 실습 | 이번 TUM 실습 |
|------|----------|--------------|
| 입력 | 서로 무관한 사진 50장 | **한 카메라의 연속 영상** (29초, 약 800프레임) |
| 재생 방식 | 1초에 1장 고정 | **실제 촬영 시간에 맞춰 재생** (처리가 느리면 실제 카메라처럼 프레임을 건너뜀) |
| 센서 | 컬러만 | **컬러 + 깊이** (픽셀마다 거리 값) |
| 판단 | 사람 있으면 정지 | **거리에 따라** 전진 / 감속 / 정지 |
| 안전장치 | 없음 | 인식 결과가 끊기면 **안전 정지** |
| 이미지 변환 | cv_bridge | 직접 만든 변환 함수 (`image_utils.py`, KeyError 16 문제 회피) |

```
rgbd_publisher ──/camera/color/image_raw──▶ yolo_detector ──/detections──▶ decision_node ──/cmd_vel──▶ (바퀴)
 "RGB-D 카메라"  ──/camera/depth/image_raw──────────────────────────────────▶   "뇌"
                                            └──/image_annotated (확인용)
```

---

## 1. 폴더 구성 (스크립트가 만들어 주는 것)

```
~/                                         (= \\wsl.localhost\Ubuntu\home\gmlck)
├── setup_tum_lab.sh                       ← 설치 스크립트 (여기에 복사해서 실행)
├── datasets/
│   ├── models/yolo11n.pt                  ← COCO 실습에서 받아둔 모델 (재사용)
│   └── tum/
│       └── rgbd_dataset_freiburg3_walking_xyz/
│           ├── rgb/          *.png        ← 컬러 영상 (파일 이름 = 촬영 시각)
│           ├── depth/        *.png        ← 깊이 영상 (16비트, 값 5000 = 1m)
│           ├── rgb.txt                    ← 컬러 사진 목록 (시각 + 파일)
│           ├── depth.txt                  ← 깊이 사진 목록
│           ├── accelerometer.txt          ← 가속도 센서 값
│           └── groundtruth.txt            ← 카메라의 실제 이동 경로 (정답)
└── robot_ws/src/tum_yolo_lab/             ← 새 패키지 (COCO 패키지와 별도)
    ├── package.xml
    ├── setup.py                           ← 실행 파일 3개 등록 완료 상태
    ├── setup.cfg
    ├── resource/tum_yolo_lab
    ├── config/params.yaml                 ← 거리 기준·속도 등 설정값
    ├── launch/tum_yolo.launch.py          ← 3개 노드 한 번에 실행
    └── tum_yolo_lab/                      ← 파이썬 코드
        ├── __init__.py
        ├── tum_dataset.py                 ← 목록 파일 읽기, 컬러-깊이 짝짓기 (ROS 무관)
        ├── image_utils.py                 ← 배열 ↔ ROS2 Image 메시지 변환
        ├── rgbd_publisher.py              ← 노드 ① 카메라 역할
        ├── yolo_detector.py               ← 노드 ② 눈 역할
        └── decision_node.py               ← 노드 ③ 뇌 역할
```

**왜 이렇게 나눴나**
- `tum_dataset.py`, `image_utils.py`처럼 **ROS와 상관없는 기능은 별도 파일**로 빼면, 노드 코드가 짧아지고 따로 테스트하기 쉬움
- 기존 `coco_yolo_lab`은 그대로 두고 **새 패키지**로 만들어서, 두 실습을 비교할 수 있음

---

## 2. 설치 스크립트 실행

### 2-1. 스크립트를 WSL 홈으로 복사
- 받은 `setup_tum_lab.sh`를 Windows 탐색기 주소창에 `\\wsl.localhost\Ubuntu\home\gmlck`를 입력해서 연 폴더로 끌어다 놓기

### 2-2. 실행
```bash
# [무엇] 홈 폴더로 이동
cd ~

# [무엇] Windows에서 복사한 파일의 줄바꿈(CRLF)이 섞였을 경우를 대비해 리눅스 형식으로 정리
# [왜]   CRLF가 섞이면 "$'\r': command not found" 에러가 남
sed -i 's/\r$//' setup_tum_lab.sh

# [무엇] 스크립트 실행 → 데이터셋 다운로드(약 0.54GB) + 패키지 생성
# [왜]   폴더 15개, 파일 12개를 손으로 만들다 생기는 위치 실수를 막기 위해 자동화
bash setup_tum_lab.sh
# [확인] 마지막에 "=== 완료 ===" 와 파일 목록 12개가 나오면 성공
```
**스크립트가 하는 일**
1. `~/robot_ws/src`, `~/datasets/models/yolo11n.pt`가 있는지 점검
2. TUM 데이터셋 다운로드 → 압축 해제 → tgz 삭제 (이미 있으면 건너뜀)
3. `tum_yolo_lab` 패키지를 생성하고, 같은 이름의 패키지가 이미 있으면 `_bak_날짜` 이름으로 백업

### 2-3. 결과 확인
```bash
ls ~/datasets/tum/rgbd_dataset_freiburg3_walking_xyz
# → accelerometer.txt  depth  depth.txt  groundtruth.txt  rgb  rgb.txt

head -5 ~/datasets/tum/rgbd_dataset_freiburg3_walking_xyz/rgb.txt
# → # 로 시작하는 설명 3줄 + "시각 rgb/시각.png" 형식 줄
```

---

## 3. 빌드

```bash
cd ~/robot_ws
colcon build --symlink-install --packages-select tum_yolo_lab
# [확인] Summary: 1 package finished

source install/setup.bash
ros2 pkg executables tum_yolo_lab
# [확인] decision_node / rgbd_publisher / yolo_detector 3개
```

---

## 4. 실행

### 4-1. 카메라 노드만 먼저 (부품 단위 확인)
```bash
ros2 run tum_yolo_lab rgbd_publisher
# [확인] '프레임 N개, 길이 28.xs, 재생 속도 x1.0 로 시작'
#        약 1초마다 '[31/N] 데이터 시각 1.00s' 로그
```
다른 터미널에서:
```bash
ros2 topic hz /camera/color/image_raw
# [확인] 약 30 (실제 카메라와 같은 속도)
ros2 run rqt_image_view rqt_image_view /camera/color/image_raw
# [확인] 사람이 걸어 다니는 사무실 영상이 움직임 (WSLg 필요)
```

### 4-2. 전체 실행 (런치)
```bash
ros2 launch tum_yolo_lab tum_yolo.launch.py
```
**정상 로그 예시**
```
[decision_node]: "person" 기준: 1.5m 이내 정지, 2.5m 이내 감속
[yolo_detector]: 준비 완료, 영상 기다리는 중
[rgbd_publisher]: 프레임 ...개, 길이 ...초, 재생 속도 x1.0 로 시작
[yolo_detector]: 감지 2개: person, chair
[decision_node]: 감속 (0.1 m/s) ← person 2.13m
[decision_node]: 정지 (0.0 m/s) ← person 1.32m
```
- 판단 노드는 **행동이 바뀔 때만** 로그를 남김 (같은 행동이 반복되면 조용함)

### 4-3. 동작 확인 명령
```bash
ros2 topic list                        # /camera/color/image_raw, /camera/depth/image_raw, /detections, /cmd_vel ...
ros2 topic hz /detections              # YOLO 처리 속도 (CPU면 30보다 훨씬 낮음 → 프레임을 건너뛰고 있다는 뜻)
ros2 topic echo /detections            # {"stamp": ..., "detections": [...]}
ros2 topic echo /cmd_vel               # linear.x 가 0.3 / 0.1 / 0.0 으로 바뀌는지
ros2 run rqt_image_view rqt_image_view /image_annotated   # 박스 그린 영상
rqt_graph                              # 노드-토픽 연결 그림
```

---

## 5. 코드 핵심 설명

### 5-1. tum_dataset.py: 컬러-깊이 짝짓기
- Kinect 카메라는 컬러와 깊이를 **정확히 같은 순간에 찍지 않음** (수 ms 차이)
- 그래서 컬러 사진마다 시간이 가장 가까운 깊이 사진을 찾고, 차이가 `max_time_diff`(0.02초) 이내일 때만 한 쌍으로 묶음
- `bisect`: 정렬된 시간 목록에서 위치를 빠르게 찾는 표준 라이브러리

### 5-2. rgbd_publisher.py: "실시간처럼" 재생하는 원리
```
재생 시작 후 흐른 시간 × rate  →  데이터 안의 "현재 시각"
→ 그 시각까지 찍힌 프레임 중 가장 최신 것을 발행
```
- 타이머는 0.01초마다 "보낼 프레임이 생겼나"만 확인
- 처리가 밀려도 시간은 계속 흐르기 때문에, **실제 카메라처럼 밀린 프레임은 건너뜀**
- 깊이 사진은 `cv2.IMREAD_UNCHANGED`로 읽어야 16비트 거리 값이 그대로 유지됨 (기본 읽기는 8비트로 깎아서 거리가 망가짐)
- 토픽 이름 `/camera/color/image_raw`는 RealSense 같은 실제 RGB-D 카메라 드라이버의 관례라서, 나중에 실제 카메라로 바꿔 끼우기 쉬움

### 5-3. yolo_detector.py
- 구독 큐크기 1: 30Hz를 CPU가 못 따라가니까 밀린 영상은 버리고 **최신 장면만** 처리
- 결과에 영상의 촬영 시각(`stamp`)을 함께 넣어서, 결과가 얼마나 오래됐는지 알 수 있게 함

### 5-4. decision_node.py: 거리 기반 판단
| 상황 | 행동 |
|------|------|
| 사람 없음 | 전진 0.3 m/s |
| 사람 2.5m 이내 | 감속 0.1 m/s |
| 사람 1.5m 이내 | 정지 |
| 사람은 있는데 거리 측정 실패 | 감속 (모르면 안전한 쪽으로) |
| 감지 결과가 1초 이상 끊김 | **안전 정지** (watchdog) |

- **거리 계산**: YOLO 박스의 가운데 50% 영역에서 깊이 값을 모아 **중앙값 ÷ 5000** = 거리(m)
  - 가운데만 쓰는 이유: 박스 가장자리에는 뒤쪽 배경이 섞임
  - 0 제외: 센서가 거리를 못 잰 픽셀
  - 중앙값: 튀는 노이즈에 덜 흔들림
- 확인 안 됨: TUM 깊이 영상은 컬러와 픽셀 위치가 완벽히 일치하지 않아서 거리에 약간 오차가 있음. 실습용으로는 충분함

---

## 6. 실험 과제

| 과제 | 방법 | 관찰할 것 |
|------|------|----------|
| 재생 속도 | params.yaml `rate: 0.5` → 런치 재실행 | 느리게 재생하면 YOLO가 건너뛰는 프레임이 줄어듦 (`ros2 topic hz /detections`) |
| 정지 거리 | 실행 중 `ros2 param set /decision_node stop_distance 2.0` | 더 멀리서부터 정지 |
| 안전장치 | 런치 실행 중 다른 터미널에서 `pkill -f yolo_detector` | 1초 뒤 '안전정지' 로그 |
| 다른 시퀀스 | `walking_static`(카메라 고정), `sitting_xyz`(앉아 있는 사람)를 받아 `dataset_dir` 변경 | 같은 코드가 다른 장면에서도 동작하는지 |
| 회전 추가 | decision_node에서 사람이 화면 왼쪽이면 `cmd.angular.z = -0.3`(오른쪽 회피) | 박스 x좌표로 방향 판단 |

---

## 7. 문제 해결

| 증상 | 원인 | 해결 |
|------|------|------|
| `$'\r': command not found` | Windows 줄바꿈(CRLF) | `sed -i 's/\r$//' setup_tum_lab.sh` 후 재실행 |
| wget 다운로드 실패 | 주소 변경 또는 네트워크 | 브라우저에서 TUM 다운로드 페이지의 fr3/walking_xyz tgz를 받아 `~/datasets/tum`에 두고 `tar -xzf 파일명.tgz` |
| `No such file or directory: .../rgb.txt` | 압축 해제 위치가 다름 | `ls ~/datasets/tum`으로 폴더 이름 확인 → params.yaml `dataset_dir` 수정 |
| `모델 파일이 없음` | yolo11n.pt 없음 | COCO 가이드 5단계로 다운로드 |
| `/detections`가 너무 느림 | CPU 추론 | `rate: 0.5`로 낮추거나 `conf`를 높임 |
| 계속 '감속 ← 거리 측정 실패' | 박스 영역 깊이가 전부 0 | 사람이 너무 가깝거나 멀면 센서가 거리를 못 잼. 정상 동작 |
| 계속 '안전정지' | yolo_detector가 죽었거나 아직 모델 로딩 중 | yolo_detector 로그 확인 |

## 8. 체크리스트
- [ ] `bash setup_tum_lab.sh` → "=== 완료 ===" 출력
- [ ] `colcon build` → Summary: 1 package finished
- [ ] `ros2 topic hz /camera/color/image_raw` ≈ 30
- [ ] 런치 실행 시 전진 / 감속 / 정지 로그가 바뀜
- [ ] `ros2 param set`으로 정지 거리를 바꿔 결과 변화 확인
- [ ] 안전장치(yolo 종료 → 안전정지) 확인

## 9. 다음 단계
1. `groundtruth.txt`(실제 카메라 이동 경로)를 `/odom` 토픽으로 발행해서 "로봇 위치" 추가
2. Gazebo 시뮬레이터의 가상 로봇에 `/cmd_vel`을 연결해서 실제로 멈추고 움직이게 하기
