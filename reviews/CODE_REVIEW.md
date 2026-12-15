# 코드 리뷰: TUM RGB-D 실습 (tum_yolo_lab) 중심

> 기준일: 2026-12-15 / 환경: Ubuntu 26.04 + ROS2 Lyrical + Python 3.14
> 심각도: **High** = 동작이 틀리거나 안전 문제 / **Medium** = 실사용에서 문제될 수 있음 / **Low** = 개선 권장
> 이전 단계인 COCO 패키지 리뷰는 [6장](#6-참고-이전-단계-coco_yolo_lab)에 따로 정리

---

## 0. 리뷰 대상과 링크

### 데이터셋
| 항목 | 링크 |
|------|------|
| TUM RGB-D 벤치마크 소개 | https://cvg.cit.tum.de/data/datasets/rgbd-dataset |
| 다운로드 페이지 (fr3/walking_xyz, 0.54GB) | https://cvg.cit.tum.de/data/datasets/rgbd-dataset/download |
| 파일 형식 설명 (rgb.txt, depth.txt, 깊이 값 5000 = 1m) | https://cvg.cit.tum.de/data/datasets/rgbd-dataset/file_formats |
| 사용한 시퀀스 tgz (스크립트가 받는 주소) | https://cvg.cit.tum.de/rgbd/dataset/freiburg3/rgbd_dataset_freiburg3_walking_xyz.tgz |
| 라이선스 | CC BY 4.0 |

- **사용 시퀀스**: `freiburg3_walking_xyz`. 사무실에서 두 사람이 걸어 다니고, 카메라는 x·y·z 방향으로 움직임. 컬러·깊이 640x480, 30Hz, 약 29초

### 코드
| 파일 | 역할 |
|------|------|
| [`tum_yolo_lab/rgbd_publisher.py`](../src/tum_yolo_lab/tum_yolo_lab/rgbd_publisher.py) | 데이터셋을 촬영 시각 기준으로 실시간 재생 → 컬러·깊이 토픽 |
| [`tum_yolo_lab/yolo_detector.py`](../src/tum_yolo_lab/tum_yolo_lab/yolo_detector.py) | YOLO 추론 → `/detections`, `/image_annotated` |
| [`tum_yolo_lab/decision_node.py`](../src/tum_yolo_lab/tum_yolo_lab/decision_node.py) | 거리 기반 전진/감속/정지 + watchdog → `/cmd_vel` |
| [`tum_yolo_lab/tum_dataset.py`](../src/tum_yolo_lab/tum_yolo_lab/tum_dataset.py) | rgb.txt·depth.txt 읽기, 컬러-깊이 짝짓기 |
| [`tum_yolo_lab/image_utils.py`](../src/tum_yolo_lab/tum_yolo_lab/image_utils.py) | 배열 ↔ Image 메시지 (bgr8, 16UC1) |
| [`config/params.yaml`](../src/tum_yolo_lab/config/params.yaml) | 재생 속도, 거리 기준, 속도, timeout |
| [`launch/tum_yolo.launch.py`](../src/tum_yolo_lab/launch/tum_yolo.launch.py) | 노드 3개 실행 |
| [`scripts/setup_tum_lab.sh`](../scripts/setup_tum_lab.sh) | 데이터셋 다운로드·검증 + 패키지 복사 |
| [`docs/04_tum_rgbd_lab.md`](../docs/04_tum_rgbd_lab.md) | 실습 가이드 |

### 노드 구성
```
rgbd_publisher ──/camera/color/image_raw──▶ yolo_detector ──/detections──▶ decision_node ──/cmd_vel──▶
               ──/camera/depth/image_raw──────────────────────────────────▶
```

---

## 1. 요약

| 대상 | High | Medium | Low | 이번 커밋에서 수정 |
|------|------|--------|-----|-------------------|
| tum_yolo_lab | 1 | 2 | 4 | 1 |
| setup_tum_lab.sh | 0 | 1 | 1 | 2 |
| coco_yolo_lab (참고) | 1 | 3 | 3 | 1 |

**총평**
- 카메라 / 인식 / 판단 노드를 나누고, ROS와 무관한 로직(`tum_dataset.py`, `image_utils.py`)을 따로 빼서 COCO 단계보다 구조가 한 단계 나아짐
- **촬영 시각 기준 실시간 재생**과 **거리 기반 판단 + 안전 정지**가 이 실습의 핵심이고, 설계 의도대로 구현됨
- 가장 큰 문제는 실행 중 파라미터 변경이 반영되지 않던 버그였고, 이번 커밋에서 수정함
- 남은 핵심 과제는 **깊이-감지 시간 동기화**와 **메시지 형식 표준화**

---

## 2. 이번 커밋에서 수정한 것

### [High · 수정됨] 실행 중 `ros2 param set`이 판단에 반영되지 않음
- **위치**: [`decision_node.py#L59`](../src/tum_yolo_lab/tum_yolo_lab/decision_node.py#L59) `reload_params()`, [`#L89`](../src/tum_yolo_lab/tum_yolo_lab/decision_node.py#L89) `det_callback`
- **문제**: `stop_distance` 등을 `__init__`에서 한 번만 읽어서, 가이드 6장의 실험(`ros2 param set /decision_node stop_distance 2.0`)을 해도 판단 기준이 바뀌지 않았음
- **수정**: 감지 결과가 들어올 때마다 `reload_params()`로 다시 읽음. `__init__`도 같은 함수를 불러서 읽는 코드는 한 곳뿐
- **더 나은 방법**: `add_post_set_parameters_callback`으로 값이 바뀔 때만 갱신 + `stop_distance < slow_distance` 같은 검증 추가

---

## 3. tum_yolo_lab 남은 지적 사항

### [Medium] 깊이 영상과 감지 결과의 시간이 어긋날 수 있음
- **위치**: [`decision_node.py#L69`](../src/tum_yolo_lab/tum_yolo_lab/decision_node.py#L69) (최신 깊이만 저장), [`#L71`](../src/tum_yolo_lab/tum_yolo_lab/decision_node.py#L71) `distance_in_box`
- **문제**: 판단 노드는 **가장 최근** 깊이 영상으로 거리를 잼. 그런데 YOLO 결과는 CPU 추론 때문에 수백 ms 전 장면일 수 있음. 이 시퀀스는 사람이 걷고 카메라도 움직여서 **박스 위치와 깊이 영상이 어긋나** 엉뚱한 거리가 나올 수 있음
- **제안**
  1. 깊이 영상을 시간 순으로 몇 장 보관하고, 감지 결과의 `stamp`([`yolo_detector.py#L61`](../src/tum_yolo_lab/tum_yolo_lab/yolo_detector.py#L61)에서 이미 담고 있음)와 가장 가까운 것을 사용
  2. 또는 `message_filters.ApproximateTimeSynchronizer`로 컬러·깊이를 묶어 yolo_detector가 거리까지 계산

### [Medium] 감지 결과를 JSON 문자열로 전달
- **위치**: [`yolo_detector.py#L61`](../src/tum_yolo_lab/tum_yolo_lab/yolo_detector.py#L61)
- **문제**: `std_msgs/String` 안의 구조를 ROS2가 모름. 오타나 구조 변경이 실행 중에야 드러나고, COCO 패키지(`[...]` 리스트)와 TUM 패키지(`{"stamp", "detections"}` 객체)의 형식이 달라 노드를 섞어 쓸 수 없음
- **제안**: `vision_msgs/Detection2DArray` 또는 직접 정의한 `Detection.msg`로 통일 (Lyrical용 vision_msgs 제공 여부는 확인 필요)

### [Low] 시작 직후 '안전정지'가 반복됨
- **위치**: [`decision_node.py#L117`](../src/tum_yolo_lab/tum_yolo_lab/decision_node.py#L117) `watchdog`
- YOLO 모델 로딩(수 초) 동안 감지 결과가 없어 정지 명령을 보냄. 안전한 동작이지만, "첫 결과 대기 중" 상태를 따로 표시하면 로그가 덜 헷갈림

### [Low] 깊이-컬러 정합(registration) 미적용
- **위치**: [`decision_node.py#L71`](../src/tum_yolo_lab/tum_yolo_lab/decision_node.py#L71)
- TUM 깊이 영상은 컬러와 픽셀 위치가 정확히 일치하지 않음 ([파일 형식 문서](https://cvg.cit.tum.de/data/datasets/rgbd-dataset/file_formats) 참고). 박스 가운데 50%만 쓰고 중앙값을 써서 오차를 줄였지만, 정확한 거리가 필요하면 카메라 보정값으로 정합 필요

### [Low] 센서 토픽 QoS가 기본값(Reliable)
- **위치**: [`rgbd_publisher.py#L44`](../src/tum_yolo_lab/tum_yolo_lab/rgbd_publisher.py#L44), [`yolo_detector.py#L39`](../src/tum_yolo_lab/tum_yolo_lab/yolo_detector.py#L39)
- 30Hz 영상은 "최신 것이 중요한" 데이터라 `qos_profile_sensor_data`(Best Effort)가 관례. 발행자와 구독자를 같이 바꿔야 하고, rqt 도구에도 영향이 있음

### [Low] 단위 테스트 없음
- [`tum_dataset.associate`](../src/tum_yolo_lab/tum_yolo_lab/tum_dataset.py#L29), [`image_utils`](../src/tum_yolo_lab/tum_yolo_lab/image_utils.py#L23), `distance_in_box`는 ROS 없이 테스트 가능한 함수임
- 리뷰 중에 임시 테스트로 확인한 것: 시간 차 0.02초를 넘는 쌍 제외, 컬러·깊이 변환 후 되돌렸을 때 원본과 일치, 1.2m 박스의 거리가 1.2로 계산됨
- → `test/` 폴더에 pytest로 남기기 권장

---

## 4. scripts/setup_tum_lab.sh

### [Medium · 수정됨] 다운로드 결과를 검증하지 않음
- 서버가 에러 대신 HTML 페이지를 돌려주면 `tar` 단계에서야 실패했음
- **수정**: [`gzip -t`](../scripts/setup_tum_lab.sh#L23)로 받은 파일이 tgz인지 먼저 확인하고, 아니면 직접 받으라는 안내와 함께 멈춤

### [Low · 수정됨] 패키지 코드가 스크립트 안에 복사돼 있음
- 코드를 고치면 스크립트를 다시 생성해야 했음 (641줄)
- **수정**: 스크립트는 데이터 다운로드와 저장소의 `src/tum_yolo_lab` 복사만 맡도록 축소 (35줄). 실행은 `git clone` 후 `bash ~/main-ROS2_Robot_Lab/scripts/setup_tum_lab.sh`

---

## 4-1. 정리(ponytail) 리팩터링 기록
동작은 그대로 두고, 같은 일을 두 번 하던 코드만 지움

| 파일 | 지운 것 | 이유 |
|------|--------|------|
| [`coco/decision_node.py`](../src/coco_yolo_lab/coco_yolo_lab/decision_node.py) | `__init__`의 파라미터 읽기·상태 변수 | 콜백이 매번 읽으므로 중복 |
| [`coco/image_publisher.py`](../src/coco_yolo_lab/coco_yolo_lab/image_publisher.py) | `os.path.isdir` 검사 | `os.listdir`가 같은 에러를 냄 |
| [`tum/decision_node.py`](../src/tum_yolo_lab/tum_yolo_lab/decision_node.py) | `__init__`의 파라미터 읽기 5줄 | `reload_params()` 호출로 대체 |
| [`tum/tum_dataset.py`](../src/tum_yolo_lab/tum_yolo_lab/tum_dataset.py) | `os.path.isfile` 반복 검사 | `open()`이 같은 에러를 냄 |
| [`scripts/setup_tum_lab.sh`](../scripts/setup_tum_lab.sh) | 패키지 코드 복사본 606줄 | 저장소 `src/`를 복사 |

일부러 남긴 것: 모델 파일 존재 검사(없으면 YOLO가 인터넷 다운로드를 시도함), 이미지 encoding 검사(잘못된 메시지 차단), 각 노드의 `main()` 반복(ROS2 관례), 입문용 주석

---

## 5. 잘한 점 (TUM)

- **실시간 재생 설계**: 고정 fps가 아니라 `rgb.txt`의 촬영 시각 기준으로 재생하고, 처리가 늦으면 프레임을 건너뜀 → 실제 카메라 조건을 재현 ([`rgbd_publisher.py#L61`](../src/tum_yolo_lab/tum_yolo_lab/rgbd_publisher.py#L61))
- **컬러-깊이 짝짓기**: Kinect가 컬러와 깊이를 다른 순간에 찍는 특성을 고려해 0.02초 이내 쌍만 사용 ([`tum_dataset.py#L29`](../src/tum_yolo_lab/tum_yolo_lab/tum_dataset.py#L29))
- **깊이 원본 보존**: `IMREAD_UNCHANGED`로 16비트 거리 값을 그대로 읽음 ([`rgbd_publisher.py#L85`](../src/tum_yolo_lab/tum_yolo_lab/rgbd_publisher.py#L85))
- **안전 지향 판단**: 거리를 모르면 감속, 감지가 끊기면 정지
- **표준 토픽 이름**: `/camera/color/image_raw`, `/cmd_vel` → 실제 RGB-D 카메라·로봇으로 교체하기 쉬움
- **cv_bridge 제거**: OpenCV 버전 충돌(KeyError 16)을 구조적으로 피함

## 6. (참고) 이전 단계: coco_yolo_lab

| 심각도 | 내용 | 위치 | 상태 |
|--------|------|------|------|
| High | 실행 중 파라미터 변경 미반영 | [`decision_node.py#L33`](../src/coco_yolo_lab/coco_yolo_lab/decision_node.py#L33) | 수정됨 |
| Medium | cv_bridge가 pip OpenCV 5.x와 충돌 (`opencv-python<5`로 회피 중) | [`yolo_detector.py#L12`](../src/coco_yolo_lab/coco_yolo_lab/yolo_detector.py#L12) | TUM의 `image_utils`로 교체 권장 |
| Medium | 감지 결과 JSON 문자열 | [`yolo_detector.py#L74`](../src/coco_yolo_lab/coco_yolo_lab/yolo_detector.py#L74) | 3장과 동일 |
| Medium | 이미지 QoS 기본값 | [`image_publisher.py#L50`](../src/coco_yolo_lab/coco_yolo_lab/image_publisher.py#L50) | 3장과 동일 |
| Low | 안전장치(timeout) 없음 | decision_node | TUM watchdog 이식 권장 |
| Low | 매 프레임 로그 | image_publisher, yolo_detector | N번에 한 번 출력 |
| Low | `fps: 0`이면 0으로 나누기 에러 | [`image_publisher.py#L55`](../src/coco_yolo_lab/coco_yolo_lab/image_publisher.py#L55) | 값 검증 추가 |

## 7. 다음 리팩터링 우선순위
1. 깊이-감지 시간 동기화 (TUM 3장 첫 항목)
2. 공용 패키지 `lab_common`에 `image_utils`를 두고 COCO도 cv_bridge 제거
3. 감지 결과를 전용 메시지로 통일
4. pytest 단위 테스트 추가
5. 센서 토픽 QoS를 Best Effort로
