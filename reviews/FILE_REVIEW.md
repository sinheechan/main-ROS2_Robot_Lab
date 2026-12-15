# 파일 리뷰

> 저장소의 모든 파일에 대해 역할, 상태, 확인할 점을 정리
> 상태: ✅ 검증 완료 / 🟡 동작하지만 개선 여지 / 📝 문서

---

## 1. 전체 구조

```
main-ROS2_Robot_Lab/
├── README.md                  저장소 안내
├── .gitignore                 빌드 결과·데이터·모델 제외
├── requirements.txt           pip 설치 목록
├── docs/                      학습 문서 5개 + 관계도 이미지 3개
├── reviews/                   코드·프로젝트·파일 리뷰
├── scripts/setup_tum_lab.sh   TUM 데이터셋 + 패키지 자동 생성
└── src/                       ROS2 패키지 2개 (~/robot_ws/src 에 넣어 빌드)
    ├── coco_yolo_lab/
    └── tum_yolo_lab/
```

**저장소 밖에 두는 것 (`.gitignore`)**: `build/ install/ log/`(빌드할 때마다 새로 생김), `datasets/`, `*.pt`(용량이 크고 공개 데이터라 각자 다운로드)

---

## 2. 루트 파일

| 파일 | 역할 | 상태 | 메모 |
|------|------|------|------|
| `README.md` | 저장소 소개, 빠른 시작, 문서 목록 | 📝 | |
| `.gitignore` | 올리지 않을 파일 목록 | ✅ | colcon 결과물, 데이터, 모델 제외 |
| `requirements.txt` | pip 패키지 | 🟡 | 버전을 `opencv-python<5`만 고정함. 재현성을 높이려면 `pip freeze` 결과로 전체 버전 고정 필요 |

## 3. docs/

| 파일 | 역할 | 상태 | 메모 |
|------|------|------|------|
| `01_setup_guide.md` | Ubuntu 기본 설정부터 ROS2·VS Code까지 10단계 설치 가이드 | 📝 | 실제 세팅한 순서와 에러를 반영 |
| `02_ros2_concepts.md` | 노드·토픽·서비스·액션·파라미터·런치·DDS 역할 | 📝 | 회사 비유 + 핵심 명령 |
| `03_coco_yolo_lab.md` | COCO 실습 교본 (0~18장) | ✅ | 끝까지 실행 확인 (2026-12-15). 파라미터 실시간 반영 수정분 포함 |
| `04_tum_rgbd_lab.md` | TUM RGB-D 실습 가이드 | 🟡 | 코드는 가짜 데이터로 단위 테스트만 함. ROS2 전체 실행 확인은 아직 |
| `05_command_log_review.md` | 실제로 친 명령을 하나씩 주석 단 기록 | 📝 | 0장에 입문용 설명 포함 |
| `images/ros2_concepts_easy.png` | ROS2 쉽게 보기 관계도 | 📝 | 용어 제목 + 쉬운 설명 버전 |
| `images/ros2_concepts_detail.png` | ROS2 구성 단위 상세 관계도 | 📝 | 토픽 이름·메시지 타입 포함 |
| `images/robot_language_flow.png` | 로봇 구동 흐름과 언어별 역할 | 📝 | 센서 → 드라이버 → 판단 → 제어 → 모터 |

## 4. scripts/

| 파일 | 역할 | 상태 | 메모 |
|------|------|------|------|
| `setup_tum_lab.sh` | TUM 데이터셋 다운로드·압축 해제 + `tum_yolo_lab` 생성 | 🟡 | 가짜 홈 폴더에서 실행해 생성 파일이 `src/tum_yolo_lab`과 같은 것을 diff로 확인. 다운로드 파일 검증 없음 (코드 리뷰 5장) |

## 5. src/coco_yolo_lab

| 파일 | 역할 | 상태 | 메모 |
|------|------|------|------|
| `package.xml` | 이름·의존성(rclpy, sensor_msgs, std_msgs, geometry_msgs, cv_bridge) | ✅ | 라이선스 Apache-2.0 |
| `setup.py` | 실행 파일 3개 등록, launch·config 설치 | ✅ | 실제 겪은 "안쪽 폴더에 setup.py" 실수를 반영한 전체본 |
| `setup.cfg` | 실행 파일 설치 위치 | ✅ | 자동 생성 형식 |
| `resource/coco_yolo_lab` | 패키지 표식 (빈 파일) | ✅ | 지우면 `ros2 run`이 패키지를 못 찾음 |
| `config/params.yaml` | 사진 경로, fps, 모델, conf, 판단 대상, 속도 | ✅ | |
| `launch/coco_yolo.launch.py` | 노드 3개 실행 (받는 쪽부터) | ✅ | |
| `coco_yolo_lab/image_publisher.py` | 사진 폴더 → `/image_raw` | 🟡 | cv_bridge 의존, 매 프레임 로그 |
| `coco_yolo_lab/yolo_detector.py` | YOLO 추론 → `/detections`, `/image_annotated` | 🟡 | cv_bridge 의존, JSON 문자열 메시지 |
| `coco_yolo_lab/decision_node.py` | 사람 있으면 정지 → `/cmd_vel` | ✅ | **이번에 수정**: 파라미터를 콜백마다 다시 읽음. 안전장치는 없음 |

## 6. src/tum_yolo_lab

| 파일 | 역할 | 상태 | 메모 |
|------|------|------|------|
| `package.xml` | 이름·의존성 (cv_bridge 없음) | ✅ | |
| `setup.py` | 실행 파일 3개 등록 | ✅ | |
| `config/params.yaml` | 데이터 경로, 재생 속도, 거리 기준, 속도, timeout | ✅ | |
| `launch/tum_yolo.launch.py` | 노드 3개 실행 | ✅ | |
| `tum_yolo_lab/tum_dataset.py` | rgb.txt/depth.txt 읽기, 컬러-깊이 짝짓기 | ✅ | ROS 무관 순수 함수. 가짜 데이터로 짝짓기·시간 차 제외 동작 확인 |
| `tum_yolo_lab/image_utils.py` | 배열 ↔ Image 메시지 (bgr8, 16UC1) | ✅ | 변환 후 되돌렸을 때 원본과 일치하는 것 확인 |
| `tum_yolo_lab/rgbd_publisher.py` | 촬영 시각 기준 실시간 재생 → 컬러·깊이 토픽 | 🟡 | ROS2 실행 확인 전 |
| `tum_yolo_lab/yolo_detector.py` | YOLO 추론, 결과에 stamp 포함 | 🟡 | ROS2 실행 확인 전 |
| `tum_yolo_lab/decision_node.py` | 거리 기반 전진/감속/정지 + watchdog | 🟡 | `distance_in_box` 단위 확인 완료. 깊이-감지 시간 어긋남 가능 (코드 리뷰 4장). **이번에 수정**: `reload_params()` |

---

## 7. 파일 정리 제안
1. `image_utils.py`를 공용 패키지로 옮겨 COCO 패키지도 사용 (중복 제거, cv_bridge 제거)
2. 각 패키지에 `test/` 폴더를 만들고 순수 함수 테스트 추가
3. `docs/`의 실습 문서 속 코드와 `src/` 코드가 이중으로 관리되고 있음 → 문서에서는 핵심 부분만 보여주고 전체 코드는 `src/` 링크로 대체하면 수정할 곳이 한 군데로 줄어듦
