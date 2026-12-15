# 코드 리뷰

> 대상: `src/coco_yolo_lab`, `src/tum_yolo_lab`, `scripts/setup_tum_lab.sh`
> 기준일: 2026-12-15 / 환경: Ubuntu 26.04 + ROS2 Lyrical + Python 3.14
> 심각도: **High** = 동작이 틀리거나 안전 문제 / **Medium** = 실사용에서 문제될 수 있음 / **Low** = 개선 권장

---

## 1. 요약

| 구분 | High | Medium | Low | 이번 커밋에서 수정 |
|------|------|--------|-----|-------------------|
| coco_yolo_lab | 1 | 3 | 3 | 1 |
| tum_yolo_lab | 1 | 2 | 3 | 1 |
| setup_tum_lab.sh | 0 | 1 | 1 | 0 |

**총평**
- 노드 단위 분리(카메라 / 인식 / 판단), 파라미터 외부화(yaml), 런치 구성 같은 ROS2 기본 구조는 잘 잡혀 있음
- TUM 패키지는 ROS와 무관한 로직(`tum_dataset.py`, `image_utils.py`)을 따로 빼서 테스트하기 쉬운 구조로 한 단계 나아감
- 가장 큰 문제는 **실행 중 파라미터 변경이 반영되지 않던 버그**였고, 이번 커밋에서 두 패키지 모두 수정함
- 남은 과제는 메시지 형식 표준화(JSON 문자열 → 전용 메시지), 깊이-감지 시간 동기화, 테스트 코드

---

## 2. 이번 커밋에서 수정한 것

### [High · 수정됨] 실행 중 `ros2 param set`이 판단에 반영되지 않음
- **위치**: `coco_yolo_lab/decision_node.py`, `tum_yolo_lab/decision_node.py`
- **문제**: 파라미터를 `__init__`에서 한 번만 읽어 `self.target` 같은 변수에 저장함. 실행 중에 `ros2 param set /decision_node target_class car`를 실행하면 ROS2 쪽 값은 바뀌지만, 코드는 처음 저장한 값을 계속 사용함
- **영향**: 교본의 실험 과제("판단 대상 바꾸기", "정지 거리 바꾸기")가 설명대로 동작하지 않음
- **수정**: 감지 결과가 들어올 때마다 파라미터를 다시 읽도록 변경 (COCO는 콜백 안에서, TUM은 `reload_params()` 함수로)
- **더 나은 방법(다음 단계)**: `add_post_set_parameters_callback`으로 값이 바뀔 때만 갱신하고, 음수 거리 같은 잘못된 값은 거부하도록 검증 추가

---

## 3. coco_yolo_lab

### [Medium] cv_bridge가 pip OpenCV 버전에 의존함
- **위치**: `image_publisher.py`, `yolo_detector.py`의 `CvBridge`
- **문제**: ultralytics가 OpenCV 5.x를 설치하면 `cv2_to_imgmsg`에서 `KeyError: 16`이 남 (실제로 겪음). 지금은 `opencv-python<5`로 고정해서 피하는 중
- **제안**: TUM 패키지의 `image_utils.py` 방식으로 통일하면 OpenCV 버전과 무관해짐. 두 패키지가 같이 쓰도록 공용 패키지(예: `lab_common`)로 분리

### [Medium] 감지 결과를 JSON 문자열(`std_msgs/String`)로 전달함
- **위치**: `yolo_detector.py` → `/detections`
- **문제**: 받는 쪽이 형식을 알 수 없어서 오타나 구조 변경이 실행 중에야 드러남. `ros2 interface show`로 구조를 확인할 수도 없음
- **제안**: `vision_msgs/Detection2DArray` 같은 표준 메시지로 바꾸기 (Lyrical 패키지 제공 여부는 확인 필요)

### [Medium] 이미지 토픽 QoS가 기본값(Reliable)
- **위치**: `create_publisher(Image, '/image_raw', 10)`
- **문제**: 카메라 영상은 "최신 것이 중요하고 하나쯤 빠져도 되는" 데이터인데, Reliable 설정은 재전송을 기다리느라 지연이 생길 수 있음
- **제안**: 센서 토픽은 `rclpy.qos.qos_profile_sensor_data`(Best Effort) 사용. 다만 발행자와 구독자의 QoS를 맞춰야 하고, rqt 도구도 영향을 받으니 이해한 뒤 적용

### [Low] 판단 노드에 안전장치(timeout)가 없음
- 감지 노드가 죽으면 마지막 명령(예: 전진)이 그대로 남음. TUM 패키지의 watchdog 방식을 이식 권장

### [Low] 로그가 매 프레임 출력됨
- `image_publisher`, `yolo_detector`가 사진마다 info 로그를 남김. fps를 올리면 화면이 도배됨 → TUM처럼 N번에 한 번만 출력

### [Low] 파라미터 값 검증 없음
- `fps: 0`이면 `1.0 / fps`에서 ZeroDivisionError. 선언할 때 범위를 검사하거나 `ParameterDescriptor`에 범위를 지정

---

## 4. tum_yolo_lab

### [High · 수정됨] 파라미터 실시간 반영 (2번 항목)

### [Medium] 깊이 영상과 감지 결과의 시간이 맞지 않을 수 있음
- **위치**: `decision_node.py`의 `latest_depth`
- **문제**: 판단 노드는 "가장 최근 깊이 영상"으로 거리를 잼. 그런데 YOLO 결과는 CPU 추론 때문에 수백 ms 전 장면일 수 있음. 사람이나 카메라가 움직이면 **박스 위치와 깊이 영상이 어긋나서** 엉뚱한 거리가 나올 수 있음
- **제안**
  1. 깊이 영상을 시간 순으로 몇 장 보관하고, 감지 결과의 `stamp`와 가장 가까운 것을 사용 (JSON에 stamp는 이미 들어 있음)
  2. 또는 `message_filters.ApproximateTimeSynchronizer`로 컬러와 깊이를 묶어서 yolo_detector가 거리까지 계산

### [Medium] COCO와 감지 메시지 구조가 다름
- COCO: `[{...}, ...]` (리스트), TUM: `{"stamp": ..., "detections": [...]}` (객체)
- 두 패키지의 노드를 섞어 쓰면 판단 노드가 바로 에러남. 3번의 전용 메시지로 통일하면 해결됨

### [Low] 시작 직후 '안전정지'가 반복됨
- YOLO 모델 로딩(수 초) 동안 감지 결과가 없어서 watchdog이 정지를 보냄. 안전한 동작이지만 로그가 헷갈릴 수 있음 → "첫 감지 결과를 받기 전" 상태를 따로 표시 권장

### [Low] 깊이-컬러 정합(registration) 미적용
- TUM 깊이 영상은 컬러와 픽셀 위치가 정확히 일치하지 않음. 박스 가운데 50%만 쓰는 방식으로 오차를 줄였지만, 정확한 거리가 필요하면 카메라 보정값으로 정합 필요

### [Low] 단위 테스트 없음
- `tum_dataset.associate`, `image_utils` 변환 함수, `distance_in_box`는 ROS 없이 테스트 가능한 순수 함수임. 리뷰 중에 임시 테스트로 동작은 확인함 → `test/` 폴더에 pytest로 남기기 권장

---

## 5. scripts/setup_tum_lab.sh

### [Medium] 다운로드 결과를 검증하지 않음
- 첫 주소가 에러 대신 HTML 페이지를 돌려주면 그 내용이 `.tgz`로 저장되고, `tar` 단계에서야 실패함
- **제안**: 받은 뒤 `file` 명령이나 크기(약 0.54GB)로 확인하고, TUM이 제공하는 md5 체크섬이 있으면 비교

### [Low] 패키지 내용이 스크립트 안에 복사돼 있음
- 코드를 고치면 스크립트도 다시 생성해야 함 (이번 커밋은 재생성 후 `src/tum_yolo_lab`과 내용이 같은 것을 diff로 확인함)
- **제안**: 저장소를 clone하는 방식이 되면 스크립트는 데이터 다운로드만 맡도록 축소

---

## 6. 잘한 점

- **노드 책임 분리**: 카메라 / 인식 / 판단이 각자 한 가지 일만 함 → 한 노드만 교체 가능 (예: 사진 → TUM 영상 → 실제 카메라)
- **토픽 이름 관례 준수**: `/cmd_vel`, `/camera/color/image_raw`를 써서 실제 로봇·시뮬레이터에 그대로 연결 가능
- **파라미터 외부화**: 경로, 기준값, 속도를 yaml로 빼서 코드 수정 없이 실험 가능
- **실시간 재생 설계 (TUM)**: 고정 fps가 아니라 촬영 시각 기준으로 재생하고, 처리가 늦으면 프레임을 건너뜀 → 실제 카메라 조건을 재현
- **안전 지향 판단 (TUM)**: 거리를 모르면 감속, 감지 결과가 끊기면 정지
- **에러 메시지**: 경로가 틀리면 어떤 경로가 없는지 바로 알려줌

## 7. 다음 리팩터링 우선순위

1. 공용 패키지 `lab_common`에 `image_utils`를 두고 두 패키지 모두 cv_bridge 제거
2. 감지 결과를 전용 메시지(`vision_msgs` 또는 직접 정의한 msg)로 바꾸기
3. 깊이-감지 시간 동기화
4. pytest 단위 테스트 추가
5. 센서 토픽 QoS를 Best Effort로 바꾸기
