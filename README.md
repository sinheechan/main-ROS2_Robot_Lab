# main-ROS2_Robot_Lab

파이썬 개발자의 ROS2 입문 실습 저장소.
YOLO 인식 결과로 로봇 속도 명령(`/cmd_vel`)을 내는 **감지 → 판단 → 행동** 파이프라인을 두 단계로 만들었다.

| 패키지 | 입력 | 판단 |
|--------|------|------|
| `coco_yolo_lab` | COCO val2017 사진 (1장/초) | 사람이 보이면 정지 |
| `tum_yolo_lab` | TUM RGB-D `fr3/walking_xyz` 연속 영상 (30Hz, 컬러+깊이) | 거리에 따라 전진/감속/정지, 감지가 끊기면 안전 정지 |

## TUM RGB-D 실습 (최종 단계)
- **데이터셋**: [TUM RGB-D](https://cvg.cit.tum.de/data/datasets/rgbd-dataset) `freiburg3_walking_xyz`. 사무실에서 두 사람이 걷는 30Hz 컬러+깊이 영상 (0.54GB)
  - [다운로드 페이지](https://cvg.cit.tum.de/data/datasets/rgbd-dataset/download) · [파일 형식](https://cvg.cit.tum.de/data/datasets/rgbd-dataset/file_formats) · [tgz 직접 받기](https://cvg.cit.tum.de/rgbd/dataset/freiburg3/rgbd_dataset_freiburg3_walking_xyz.tgz)
- **코드**: [`src/tum_yolo_lab`](src/tum_yolo_lab)
  - [`rgbd_publisher.py`](src/tum_yolo_lab/tum_yolo_lab/rgbd_publisher.py): 촬영 시각 기준 실시간 재생
  - [`yolo_detector.py`](src/tum_yolo_lab/tum_yolo_lab/yolo_detector.py): YOLO 추론
  - [`decision_node.py`](src/tum_yolo_lab/tum_yolo_lab/decision_node.py): 거리 기반 전진/감속/정지 + 안전 정지
- **설치 스크립트**: [`scripts/setup_tum_lab.sh`](scripts/setup_tum_lab.sh) (데이터 다운로드·검증 + 패키지를 워크스페이스로 복사)
- **가이드**: [`docs/04_tum_rgbd_lab.md`](docs/04_tum_rgbd_lab.md)

```
rgbd_publisher ──/camera/color/image_raw──▶ yolo_detector ──/detections──▶ decision_node ──/cmd_vel──▶
               ──/camera/depth/image_raw──────────────────────────────────▶
```

![ROS2 구성 단위](docs/images/ros2_concepts_easy.png)

## 환경
- Windows WSL2 + Ubuntu 26.04 (resolute)
- ROS2 Lyrical Luth, Python 3.14
- ultralytics YOLO11n (CPU), OpenCV 4.x

## 구조
```
docs/       학습 문서 (설치 → 개념 → COCO 실습 → TUM 실습 → 명령 기록)
reviews/    코드 리뷰 · 프로젝트 리뷰 · 파일 리뷰
scripts/    TUM 데이터셋 + 패키지 자동 생성 스크립트
src/        ROS2 패키지 (워크스페이스의 src 에 넣어 빌드)
```

## 빠른 시작
```bash
# 1) 패키지를 워크스페이스로 복사
git clone https://github.com/sinheechan/main-ROS2_Robot_Lab.git ~/main-ROS2_Robot_Lab
cp -r ~/main-ROS2_Robot_Lab/src/* ~/robot_ws/src/

# 2) pip 라이브러리 (torch CPU는 requirements.txt 주석 참고)
pip3 install --user --break-system-packages -r ~/main-ROS2_Robot_Lab/requirements.txt

# 3) 데이터 준비: COCO는 docs/03 4장, TUM은 bash ~/main-ROS2_Robot_Lab/scripts/setup_tum_lab.sh

# 4) 빌드·실행
cd ~/robot_ws
colcon build --symlink-install
source install/setup.bash
ros2 launch tum_yolo_lab tum_yolo.launch.py
```

## 문서
| 문서 | 내용 |
|------|------|
| [01 설치 가이드](docs/01_setup_guide.md) | Ubuntu 기본 설정 → ROS2 → 워크스페이스 → VS Code |
| [02 ROS2 개념](docs/02_ros2_concepts.md) | 노드·토픽·서비스·액션·파라미터·런치·DDS |
| [03 COCO 실습 교본](docs/03_coco_yolo_lab.md) | 첫 패키지부터 런치까지 |
| [04 TUM RGB-D 실습](docs/04_tum_rgbd_lab.md) | 실시간 재생, 깊이 기반 판단, 안전장치 |
| [05 명령 기록](docs/05_command_log_review.md) | 실제로 친 명령과 이유 |

## 리뷰
- [코드 리뷰](reviews/CODE_REVIEW.md): 심각도별 문제와 수정 내역
- [프로젝트 리뷰](reviews/PROJECT_REVIEW.md): 진행 과정, 겪은 문제 13개, 다음 단계
- [파일 리뷰](reviews/FILE_REVIEW.md): 파일별 역할과 상태

## 데이터 출처
- COCO: https://cocodataset.org (어노테이션 CC BY 4.0, 이미지는 Flickr 이용 약관)
- TUM RGB-D: https://cvg.cit.tum.de/data/datasets/rgbd-dataset (CC BY 4.0)
