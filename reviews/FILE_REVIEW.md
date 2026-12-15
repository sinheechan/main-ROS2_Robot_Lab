# 파일 리뷰: TUM RGB-D 실습 중심

> 저장소 파일마다 역할, 상태, 확인할 점을 정리 (파일 이름을 누르면 해당 파일로 이동)
> 상태: ✅ 검증 완료 / 🟡 동작하지만 개선 여지 또는 실행 확인 전 / 📝 문서

---

## 0. 데이터셋 (저장소 밖, 스크립트로 다운로드)

| 항목 | 내용 |
|------|------|
| 이름 | TUM RGB-D `freiburg3_walking_xyz` |
| 소개 | https://cvg.cit.tum.de/data/datasets/rgbd-dataset |
| 다운로드 | https://cvg.cit.tum.de/data/datasets/rgbd-dataset/download (fr3/walking_xyz 줄의 tgz, 0.54GB) |
| 직접 주소 | https://cvg.cit.tum.de/rgbd/dataset/freiburg3/rgbd_dataset_freiburg3_walking_xyz.tgz |
| 파일 형식 | https://cvg.cit.tum.de/data/datasets/rgbd-dataset/file_formats |
| 저장 위치 | `~/datasets/tum/rgbd_dataset_freiburg3_walking_xyz/` |
| 라이선스 | CC BY 4.0 |

압축을 풀면 생기는 파일 (이번 실습에서 쓰는 것 ✔)

| 파일 | 내용 | 사용 |
|------|------|------|
| `rgb/*.png` | 컬러 영상 640x480, 파일 이름 = 촬영 시각 | ✔ |
| `depth/*.png` | 깊이 영상 16비트, 값 5000 = 1m | ✔ |
| `rgb.txt`, `depth.txt` | 시각 + 파일 경로 목록 | ✔ |
| `accelerometer.txt` | 가속도 센서 값 | 다음 단계 |
| `groundtruth.txt` | 카메라의 실제 이동 경로 (정답) | 다음 단계 (`/odom`) |

---

## 1. 저장소 구조

```
main-ROS2_Robot_Lab/
├── README.md
├── .gitignore                 빌드 결과·데이터·모델 제외
├── requirements.txt           pip 설치 목록
├── docs/                      학습 문서 5개 + 관계도 이미지 3장
├── reviews/                   코드·프로젝트·파일 리뷰
├── scripts/setup_tum_lab.sh   TUM 데이터셋 다운로드 + 패키지 복사
└── src/
    ├── tum_yolo_lab/          ← 이번 리뷰의 주 대상
    └── coco_yolo_lab/         ← 이전 단계
```

---

## 2. src/tum_yolo_lab (주 대상)

| 파일 | 역할 | 상태 | 메모 |
|------|------|------|------|
| [`package.xml`](../src/tum_yolo_lab/package.xml) | 이름·의존성 (cv_bridge 없음) | ✅ | Apache-2.0 |
| [`setup.py`](../src/tum_yolo_lab/setup.py) | 실행 파일 3개 등록, launch·config 설치 | ✅ | |
| [`setup.cfg`](../src/tum_yolo_lab/setup.cfg) | 실행 파일 설치 위치 | ✅ | |
| [`resource/tum_yolo_lab`](../src/tum_yolo_lab/resource/tum_yolo_lab) | 패키지 표식 (빈 파일) | ✅ | 지우면 `ros2 run`이 못 찾음 |
| [`config/params.yaml`](../src/tum_yolo_lab/config/params.yaml) | 데이터 경로, 재생 속도, 거리 기준, 속도, timeout | ✅ | |
| [`launch/tum_yolo.launch.py`](../src/tum_yolo_lab/launch/tum_yolo.launch.py) | 노드 3개 실행 (받는 쪽부터) | ✅ | |
| [`tum_yolo_lab/tum_dataset.py`](../src/tum_yolo_lab/tum_yolo_lab/tum_dataset.py) | rgb.txt·depth.txt 읽기, 컬러-깊이 짝짓기 | ✅ | 가짜 데이터로 짝짓기·시간 차 제외 확인 |
| [`tum_yolo_lab/image_utils.py`](../src/tum_yolo_lab/tum_yolo_lab/image_utils.py) | 배열 ↔ Image 메시지 (bgr8, 16UC1) | ✅ | 변환 후 되돌렸을 때 원본과 일치 확인 |
| [`tum_yolo_lab/rgbd_publisher.py`](../src/tum_yolo_lab/tum_yolo_lab/rgbd_publisher.py) | 촬영 시각 기준 실시간 재생 → 컬러·깊이 토픽 | 🟡 | ROS2 전체 실행 확인 전 |
| [`tum_yolo_lab/yolo_detector.py`](../src/tum_yolo_lab/tum_yolo_lab/yolo_detector.py) | YOLO 추론, 결과에 촬영 시각 포함 | 🟡 | ROS2 전체 실행 확인 전, JSON 메시지 |
| [`tum_yolo_lab/decision_node.py`](../src/tum_yolo_lab/tum_yolo_lab/decision_node.py) | 거리 기반 전진/감속/정지 + watchdog | 🟡 | `distance_in_box` 확인 완료. **이번에 수정**: `reload_params()`. 깊이-감지 시간 어긋남 가능 |

## 3. scripts/ · docs/

| 파일 | 역할 | 상태 | 메모 |
|------|------|------|------|
| [`scripts/setup_tum_lab.sh`](../scripts/setup_tum_lab.sh) | 데이터셋 다운로드·gzip 검증·압축 해제 + `src/tum_yolo_lab` 복사 | ✅ | 35줄. 가짜 홈 폴더에서 복사 결과가 `src/tum_yolo_lab`과 같고, 재실행 시 백업되는 것 확인 |
| [`docs/04_tum_rgbd_lab.md`](../docs/04_tum_rgbd_lab.md) | TUM 실습 가이드 (구조, 실행, 코드 설명, 실험, 문제 해결) | 📝 | |
| [`docs/01_setup_guide.md`](../docs/01_setup_guide.md) | Ubuntu 기본 설정부터 ROS2·VS Code까지 | 📝 | |
| [`docs/02_ros2_concepts.md`](../docs/02_ros2_concepts.md) | ROS2 구성 단위별 역할 | 📝 | |
| [`docs/03_coco_yolo_lab.md`](../docs/03_coco_yolo_lab.md) | COCO 실습 교본 | ✅ | 끝까지 실행 확인 (2026-12-15) |
| [`docs/05_command_log_review.md`](../docs/05_command_log_review.md) | 실제 친 명령 주석 기록 | 📝 | |
| [`docs/images/`](../docs/images) | 관계도 3장 | 📝 | |

## 4. src/coco_yolo_lab (이전 단계)

| 파일 | 역할 | 상태 | 메모 |
|------|------|------|------|
| [`package.xml`](../src/coco_yolo_lab/package.xml) | 의존성에 cv_bridge 포함 | ✅ | |
| [`setup.py`](../src/coco_yolo_lab/setup.py) | 실행 파일 3개 등록 | ✅ | 실제 겪은 "안쪽 폴더에 setup.py" 실수를 반영한 전체본 |
| [`config/params.yaml`](../src/coco_yolo_lab/config/params.yaml) | 사진 경로, fps, 모델, 판단 대상 | ✅ | |
| [`launch/coco_yolo.launch.py`](../src/coco_yolo_lab/launch/coco_yolo.launch.py) | 노드 3개 실행 | ✅ | |
| [`coco_yolo_lab/image_publisher.py`](../src/coco_yolo_lab/coco_yolo_lab/image_publisher.py) | 사진 폴더 → `/image_raw` | 🟡 | cv_bridge 의존, 매 프레임 로그 |
| [`coco_yolo_lab/yolo_detector.py`](../src/coco_yolo_lab/coco_yolo_lab/yolo_detector.py) | YOLO 추론 | 🟡 | cv_bridge 의존 |
| [`coco_yolo_lab/decision_node.py`](../src/coco_yolo_lab/coco_yolo_lab/decision_node.py) | 사람 있으면 정지 | ✅ | **이번에 수정**: 파라미터 다시 읽기 |

## 5. 루트 파일

| 파일 | 역할 | 상태 | 메모 |
|------|------|------|------|
| [`README.md`](../README.md) | 저장소 소개, 빠른 시작 | 📝 | |
| [`.gitignore`](../.gitignore) | `build/ install/ log/`, `datasets/`, `*.pt`, `*.tgz` 제외 | ✅ | 데이터·모델은 용량이 커서 각자 다운로드 |
| [`requirements.txt`](../requirements.txt) | ultralytics, `opencv-python<5` | 🟡 | 재현성을 높이려면 `pip freeze`로 전체 버전 고정 |

---

## 6. 파일 정리 제안
1. `image_utils.py`를 공용 패키지로 옮겨 COCO도 사용 (중복·cv_bridge 제거)
2. `tum_yolo_lab/test/`에 `tum_dataset`, `image_utils`, `distance_in_box` 테스트 추가
3. 문서 속 전체 코드와 `src/` 코드가 이중 관리되고 있음 → 문서는 핵심 부분만 보여주고 전체 코드는 `src/` 링크로 대체
4. `groundtruth.txt`를 읽어 `/odom`을 발행하는 노드 추가
