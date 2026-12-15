# 프로젝트 리뷰: ROS2 Robot Lab

> 기간: 2026-12-11 ~ 2026-12-15
> 목표: 파이썬 개발자가 ROS2로 로봇의 "감지 → 판단 → 행동" 흐름을 직접 만들어 보기
> 환경: Windows WSL2 + Ubuntu 26.04 + ROS2 Lyrical + VS Code

---

## 1. 한 줄 요약
**ROS2 개발 환경을 처음부터 세팅하고, 정지 사진(COCO)에서 연속 RGB-D 영상(TUM)으로 단계를 올리며, YOLO 인식 결과로 로봇 속도 명령(`/cmd_vel`)을 내는 노드 3개짜리 파이프라인을 두 버전으로 완성함.**

---

## 2. 무엇을 만들었나

| 단계 | 산출물 | 핵심 내용 |
|------|--------|----------|
| 1. 환경 세팅 | `docs/01_setup_guide.md` | WSL Ubuntu 26.04에 ROS2 Lyrical 설치, 환경 적용, 워크스페이스, VS Code 연결 |
| 2. 개념 정리 | `docs/02_ros2_concepts.md`, `docs/images/` | 노드·토픽·서비스·액션·파라미터·런치·DDS 역할과 관계도 |
| 3. COCO 실습 | `src/coco_yolo_lab`, `docs/03_coco_yolo_lab.md` | 사진 50장 → YOLO → "사람 있으면 정지" |
| 4. TUM 실습 | [`src/tum_yolo_lab`](../src/tum_yolo_lab), [`docs/04`](../docs/04_tum_rgbd_lab.md), [`setup_tum_lab.sh`](../scripts/setup_tum_lab.sh) | 30Hz 실시간 재생 + 깊이로 거리 판단(전진/감속/정지) + 안전 정지 |
| 5. 회고 | `reviews/` | 코드·파일·프로젝트 리뷰 |

### 시스템 구조 (TUM 버전)
```
rgbd_publisher ──/camera/color/image_raw──▶ yolo_detector ──/detections──▶ decision_node ──/cmd_vel──▶
               ──/camera/depth/image_raw──────────────────────────────────▶
```

### COCO → TUM에서 올라간 것
| 항목 | COCO | TUM |
|------|------|-----|
| 입력 | 서로 무관한 사진 | 한 카메라의 연속 영상 |
| 재생 | 1장/초 고정 | 촬영 시각 기준 실시간, 늦으면 건너뜀 |
| 센서 | 컬러 | 컬러 + 깊이 |
| 판단 | 사람 유무 | 거리 3단계 + 측정 실패 대응 + 안전 정지 |
| 코드 구조 | 노드 파일만 | 순수 로직 분리 (`tum_dataset`, `image_utils`) |

---

## 3. TUM RGB-D 실습 상세 (최종 단계)

### 3-1. 데이터셋
| 항목 | 내용 |
|------|------|
| 시퀀스 | `freiburg3_walking_xyz`: 사무실에서 두 사람이 걷고, 카메라가 x·y·z로 이동 |
| 센서 | 컬러 + 깊이 640x480, 30Hz, 약 29초 |
| 용량 | tgz 0.54GB |
| 라이선스 | CC BY 4.0 |
| 소개 | https://cvg.cit.tum.de/data/datasets/rgbd-dataset |
| 다운로드 | https://cvg.cit.tum.de/data/datasets/rgbd-dataset/download |
| 파일 형식 | https://cvg.cit.tum.de/data/datasets/rgbd-dataset/file_formats |
| 직접 주소 | https://cvg.cit.tum.de/rgbd/dataset/freiburg3/rgbd_dataset_freiburg3_walking_xyz.tgz |

**이 데이터를 고른 이유**: COCO는 서로 무관한 사진이라 "한 카메라로 실시간 촬영한" 조건을 재현할 수 없었음. TUM은 한 카메라의 연속 영상이고, 깊이와 걸어 다니는 사람이 있어 "사람이 가까워지면 정지" 판단을 시험하기 좋음

### 3-2. 코드
| 파일 | 역할 |
|------|------|
| [`rgbd_publisher.py`](../src/tum_yolo_lab/tum_yolo_lab/rgbd_publisher.py) | 촬영 시각 기준 실시간 재생, 늦으면 프레임 건너뜀 |
| [`yolo_detector.py`](../src/tum_yolo_lab/tum_yolo_lab/yolo_detector.py) | YOLO11n 추론, 결과에 촬영 시각 포함 |
| [`decision_node.py`](../src/tum_yolo_lab/tum_yolo_lab/decision_node.py) | 박스 가운데 깊이의 중앙값으로 거리 계산 → 1.5m 정지 / 2.5m 감속 / 그 외 전진, 1초 끊기면 안전 정지 |
| [`tum_dataset.py`](../src/tum_yolo_lab/tum_yolo_lab/tum_dataset.py) | 컬러-깊이 사진을 0.02초 이내끼리 짝지음 |
| [`image_utils.py`](../src/tum_yolo_lab/tum_yolo_lab/image_utils.py) | cv_bridge 대체 변환 함수 |
| [`params.yaml`](../src/tum_yolo_lab/config/params.yaml) · [`launch`](../src/tum_yolo_lab/launch/tum_yolo.launch.py) | 설정값, 한 번에 실행 |
| [`setup_tum_lab.sh`](../scripts/setup_tum_lab.sh) | 데이터 다운로드·검증 + 패키지 복사 |
| [`docs/04_tum_rgbd_lab.md`](../docs/04_tum_rgbd_lab.md) | 실습 가이드 |

### 3-3. 검증 상태
| 항목 | 상태 |
|------|------|
| 컬러-깊이 짝짓기, 영상 변환, 거리 계산 함수 | 가짜 데이터로 단위 확인 완료 |
| 설치 스크립트 | 복사 결과가 `src/tum_yolo_lab`과 같은 것, HTML 파일을 gzip 검사가 거르는 것 확인 |
| ROS2에서 3개 노드 전체 실행 | **확인 전**: 실행 후 `ros2 topic hz`, `/cmd_vel` 변화로 확인 예정 |

### 3-4. 코드 리뷰에서 나온 핵심 과제
- 실행 중 파라미터 변경 미반영 → **수정함**
- 깊이 영상과 감지 결과의 시간 어긋남 → 다음 개선 1순위
- 상세: [CODE_REVIEW.md](CODE_REVIEW.md)

---

## 4. 진행 중 겪은 문제와 해결 (배운 점)

| # | 문제 | 원인 | 해결 | 배운 점 |
|---|------|------|------|--------|
| 1 | `~sudo: command not found` | 프롬프트 `~`가 같이 복사됨 | `sudo`부터 입력 | 프롬프트와 명령을 구분 |
| 2 | `setlocale` 경고 | 1번 때문에 로케일 단계 누락 | locale-gen 재실행 | 앞 단계 실패가 뒤에서 다른 증상으로 나타남 |
| 3 | `ros-humble-*` 패키지 없음 | Ubuntu 26.04는 Lyrical 짝 | 배포판 이름 교체 | **ROS2 배포판 = Ubuntu 버전과 짝** |
| 4 | `node list` 빈 화면 | talker 종료 후 조회 | 켜둔 채 다른 터미널에서 조회 | 노드는 실행 중일 때만 존재 |
| 5 | 빌드 버튼 인식 안 됨 | tasks.json이 `.vscode/` 밖에 있음 | 위치 이동 | VS Code 설정 파일 위치 규칙 |
| 6 | Ctrl+Shift+B → 빅스비 | 삼성 단축키 충돌 | 명령 팔레트 사용 | — |
| 7 | Microsoft ROS 확장 지원 종료 | — | Robotics Developer Environment로 교체 | 도구도 바뀌니 경고 메시지 확인 |
| 8 | `pkg create`: package_name required | `--dependencies`가 뒤 단어를 전부 가져감 | 이름을 맨 앞에 | 여러 값을 받는 옵션 뒤 순서 주의 |
| 9 | 여러 줄 명령 붙여넣기 깨짐 | `\` 줄 이음이 깨짐 | 한 줄 명령 | — |
| 10 | 실행 파일 미등록 | 안쪽 폴더에 setup.py를 새로 만듦, config/launch 위치 틀림 | 바깥으로 이동, 전체본으로 교체 | **패키지 폴더 vs 파이썬 모듈 폴더 구분** |
| 11 | `KeyError: 16` | pip OpenCV 5.1.0과 cv_bridge 불일치 | `opencv-python<5` 또는 직접 변환 | pip와 apt 패키지가 섞이면 충돌 가능 |
| 12 | `RcutilsLogger has no attribute 'warn'` | Lyrical에서 `warn()` 제거 | `warning()` | 최신 배포판의 API 변경 |
| 13 | 실행 중 파라미터 변경 미반영 | 시작 때 한 번만 읽음 | 콜백마다 다시 읽기 (리뷰 중 발견) | 파라미터 = 선언 + 읽는 시점 |

---

## 5. 잘된 점
- **부품 단위로 확인하고 조립**: YOLO 단독 테스트 → 노드 개별 실행 → 런치 순서로 진행해서 에러 위치를 빠르게 좁힘
- **문서화**: 모든 명령에 `[무엇] / [왜] / [확인]` 주석을 달아서, 다시 볼 때나 남에게 설명할 때 그대로 쓸 수 있음
- **실제 겪은 에러를 교본에 반영**: 문제 해결 표가 추측이 아니라 실제 기록임
- **단계적 난이도**: 정지 사진 → 연속 영상 + 깊이 → (다음) 시뮬레이터
- **기존 역량 활용**: YOLO·파이썬 경험을 ROS2 노드로 감싸는 방식이라 빠르게 결과를 냄

## 6. 아쉬운 점
- 실제 로봇이나 시뮬레이터가 없어서 `/cmd_vel`의 결과를 숫자로만 확인함
- 감지 결과를 JSON 문자열로 주고받아 ROS2 메시지 형식을 제대로 다루지 못함
- 테스트 코드 없이 수동 확인에 의존
- pip(`--break-system-packages`)와 apt 패키지가 섞인 환경이라 재현성이 약함
- GPU 없이 CPU 추론이라 실시간(30Hz) 처리에 못 미침

## 7. 다음 단계 (우선순위)
1. **Gazebo 시뮬레이터 연결**: 가상 로봇에 `/cmd_vel`을 연결해서 실제로 멈추고 움직이게 하기
2. **전용 메시지 정의**: `Detection.msg`를 만들어 C++ 패키지(`ament_cmake`) 빌드까지 경험
3. **TF·좌표계**: `groundtruth.txt`로 `/odom`, `/tf` 발행 → RViz에서 카메라 경로 시각화
4. **pytest + GitHub Actions**: 순수 함수 테스트 자동화
5. **Docker 환경화**: ROS2 + 파이썬 라이브러리 버전을 고정해서 어디서나 같은 결과 재현

## 8. 포트폴리오 관점 요약
- **사용 기술**: ROS2 Lyrical (rclpy, launch, parameters, topics), YOLO11(ultralytics), OpenCV, NumPy, WSL2, colcon
- **보여줄 수 있는 역량**: 로봇 미들웨어 구조 이해, 센서 데이터 파이프라인 설계, 실시간 처리 제약(프레임 드롭, 큐 크기) 고려, 안전 로직(watchdog), 문제 해결 기록
- **데이터 엔지니어 경험과의 연결**: 센서 스트림 수집 → 동기화(컬러-깊이 짝짓기) → 추론 → 의사결정으로 이어지는 흐름이 데이터 파이프라인 설계와 같은 구조
