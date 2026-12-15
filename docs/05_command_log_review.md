# ROS2 내가 실제로 친 명령 검토 (명령 단위 주석)

> 환경: WSL Ubuntu 26.04 (resolute) + ROS2 Lyrical + VS Code (WSL 연결)
> 형식: 명령 한 줄 = 무엇을 하는지 + 왜 치는지 + 결과 확인법

---

## 0. 입문용 설명: 내가 뭘 설치했고, 왜 설치했나

### 0-1. 한 줄로 먼저
**로봇을 움직이는 프로그램을 만들려면 "로봇용 공통 규칙(ROS2)"과 "그걸 쓸 작업 환경(Ubuntu + VS Code)"이 필요해서, 그 둘을 깔고 연결한 거야.**

### 0-2. 비유로 이해하기
로봇을 "회사"라고 생각하면 쉬워.

| ROS2 용어 | 회사 비유 | 설명 |
|-----------|-----------|------|
| 노드 | 직원 | 일을 하나씩 맡은 작은 프로그램 (카메라 담당, 바퀴 담당 등) |
| 토픽 | 단체 채팅방 | 직원이 메시지를 올리면 구독한 사람이 받음 |
| 서비스 | 전화 문의 | 한 번 물어보고 한 번 답을 받음 |
| 액션 | 오래 걸리는 업무 요청 | "저기까지 가줘" → 진행 상황 보고 → 완료 보고 |
| ROS2 | 사내 메신저 + 업무 규칙 | 직원들이 서로 대화하는 공통 시스템 |
| colcon build | 레시피를 실제 요리로 만드는 주방 | 내가 쓴 코드를 실행 가능한 상태로 만듦 |

왜 필요하냐면, 로봇 하나를 움직이는 데도 카메라, 판단, 바퀴 제어처럼 **여러 프로그램이 동시에 돌고 서로 정보를 주고받아야** 해. ROS2는 이 "서로 대화하는 방법"을 이미 만들어둔 도구라서, 직접 통신 코드를 처음부터 짤 필요가 없어져.

### 0-3. 설치한 것 하나씩 (무엇 → 왜)

| 설치한 것 | 한마디로 | 왜 필요한가 |
|-----------|----------|-------------|
| **WSL + Ubuntu** | 윈도우 안에서 쓰는 리눅스 | ROS2는 리눅스(Ubuntu)에서 가장 잘 돌아감. 윈도우를 지우지 않고 리눅스를 같이 쓰는 방법 |
| **apt update / upgrade** | 리눅스용 앱스토어의 "목록 새로고침 + 업데이트" | 낡은 목록으로 설치하면 패키지를 못 찾거나 충돌이 남. 설치 전에 깨끗하게 정리 |
| **locales (로케일 설정)** | 시스템의 언어·글자 규칙 설정 | ROS2가 UTF-8 글자 규칙을 전제로 만들어져서, 없으면 경고가 뜨고 빌드 중 글자 깨짐이 날 수 있음 (실제로 경고가 떴고 해결함) |
| **ROS2 Lyrical (ros-lyrical-desktop)** | 로봇용 사내 메신저 본체 + 도구 모음 | 노드·토픽·서비스·액션 같은 통신 기능, 데모 예제, 시각화 도구(RViz)가 한 번에 들어 있음. Lyrical은 네 Ubuntu 26.04에 맞는 버전 |
| **ros-dev-tools, colcon** | 개발·빌드 도구 | 내가 짠 코드를 ROS2가 실행할 수 있게 "조립"해주는 도구 (colcon build) |
| **python3-pip** | 파이썬 부품 설치기 | 파이썬 코드에서 쓸 외부 라이브러리(OpenCV 등)를 추가로 설치할 때 사용 |
| **VS Code** | 코드 쓰는 편집기 | 코드 작성, 빌드, 오류 확인을 한 화면에서 처리 |
| **VS Code 확장 (Robotics Developer Environment, Python, C/C++, CMake)** | 편집기에 붙이는 부가 기능 | 자동완성, 문법 오류 표시, ROS 인식. 없으면 일반 메모장 수준 |
| **rqt** | 로봇 상태를 화면으로 보는 도구 | 노드·토픽 연결 그래프를 눈으로 확인 (humble 명령은 실패해서 lyrical로 다시 시도해야 함, 설치 완료는 확인 안 됨) |

- 확인 안 됨: ROS2 본체를 가이드 명령대로 설치한 걸로 보이는데, 설치 명령 화면은 직접 확인하지 못했어 (`ros2` 명령이 동작하는 것은 확인됨)

### 0-4. 설정한 것 (설치는 아니지만 꼭 필요한 것)

| 한 일 | 한마디로 | 왜 필요한가 |
|-------|----------|-------------|
| **source setup.bash** | ROS2 전원 켜기 | 설치만 하면 ros2 명령이 어디 있는지 터미널이 모름. 이 명령으로 위치를 알려줌 |
| **.bashrc에 source 추가** | 터미널 켤 때 자동으로 전원 켜기 | 새 터미널마다 직접 치는 번거로움 제거 |
| **robot_ws 폴더** | 내 작업 책상 | 내가 만드는 코드와 빌드 결과를 한곳에 모음. 시스템 ROS2를 건드리지 않아 안전 |
| **tasks.json** | VS Code의 "빌드 버튼" 설정 | 긴 빌드 명령을 매번 치지 않고 메뉴 한 번으로 실행 |

### 0-5. 그래서 지금 어디까지 왔나
1. 리눅스 환경 준비 (Ubuntu, 로케일) → 완료
2. ROS2 설치와 환경 적용 → 완료 (`ros2` 명령 동작 확인)
3. 작업 폴더와 VS Code 빌드 버튼 → 완료 (`Summary: 0 packages finished`는 아직 코드가 없어서 정상)
4. 아직 안 한 것: talker/listener 통신 확인, 내 첫 패키지 만들기

**즉, 지금은 "공구 세팅이 끝난 상태"고, 다음 단계가 "첫 노드를 직접 만들어 보는 것"이야.**

---

## A. 작업 폴더 · 편집기

### A-1. 워크스페이스로 이동
```bash
cd ~/robot_ws
# [무엇] 홈(~) 아래 robot_ws 폴더로 이동
# [왜]   colcon build와 VS Code 열기는 워크스페이스 최상위에서 해야 함
# [확인] 프롬프트가 ~/robot_ws$ 로 바뀜
```

### A-2. VS Code 열기
```bash
code .
# [무엇] 현재 폴더(.)를 VS Code로 열기. WSL에서 치면 'WSL: Ubuntu'로 연결됨
# [왜]   폴더 단위로 열어야 .vscode/ 설정(tasks.json 등)이 적용됨
# [확인] 왼쪽 아래 초록색 'WSL: Ubuntu' 표시
```

---

## B. 패키지 관리 (apt)

### B-1. 패키지 목록 갱신
```bash
sudo apt update
# [무엇] 저장소에서 '설치 가능한 패키지 목록'만 새로 받음 (설치는 안 함)
# [왜]   목록이 낡으면 최신 패키지를 못 찾거나 버전 충돌이 남
# [확인] 'Hit:' 또는 'Get:' 줄이 나오고 packages.ros.org/ros2 resolute가 Hit이면 ROS 저장소 정상
```

### B-2. 설치된 패키지 업그레이드
```bash
sudo apt upgrade -y
# [무엇] 이미 깔린 패키지를 새 버전으로 올림. -y = 확인 질문에 자동 yes
# [왜]   ROS 설치 전에 시스템을 최신으로 맞춰 의존성 충돌을 줄임
# [확인] 'Not Upgrading: 11'은 Ubuntu가 단계 배포 중이라 보류된 것, 에러 아님
```

### B-3. pip 설치 확인
```bash
sudo apt-get install python3-pip
# [무엇] 파이썬 패키지 관리자 pip 설치 (apt-get은 apt와 같은 역할의 옛 이름)
# [왜]   파이썬 ROS 패키지에서 추가 라이브러리를 pip로 설치할 때 필요
# [확인] 'already the newest version'이면 이미 설치됨, 추가 작업 없음
```

### B-4. rqt 설치 (수정본)
```bash
# 틀린 명령 (humble은 22.04용, 네 환경엔 없음)
sudo apt-get install ros-humble-rqt ros-humble-rqt-common-plugins
# → E: Unable to locate package

# 맞는 명령
sudo apt-get install ros-lyrical-rqt ros-lyrical-rqt-common-plugins
# [무엇] rqt(ROS 그래픽 도구)와 기본 플러그인 설치
# [왜]   토픽 그래프, 메시지 확인, 그래프 그리기를 화면으로 볼 수 있음
# [주의] ros-<배포판>-* 패키지명은 배포판 이름(lyrical)과 반드시 일치해야 함
# [주의] GUI라서 WSL에서 창이 뜨려면 Windows 11의 WSLg 필요 (확인 안 됨)
```

---

## C. ROS2 환경 적용

### C-1. 현재 터미널에 ROS2 적용
```bash
source /opt/ros/lyrical/setup.bash
# [무엇] ROS2 경로·환경변수(PATH, ROS_DISTRO 등)를 현재 터미널에 불러옴
# [왜]   설치만으로는 ros2 명령이 안 잡힘. 터미널마다 한 번 필요
# [확인] 에러 없이 조용히 끝나면 정상. printenv | grep ROS_DISTRO → ROS_DISTRO=lyrical
```

### C-2. 새 터미널에도 자동 적용
```bash
echo "source /opt/ros/lyrical/setup.bash" >> ~/.bashrc
# [무엇] 위 source 명령을 ~/.bashrc 맨 끝에 한 줄 추가 (>> 는 덧붙이기, > 는 덮어쓰기라 위험)
# [왜]   .bashrc는 터미널 시작 때 자동 실행되므로 매번 source 안 쳐도 됨
# [주의] 여러 번 실행하면 같은 줄이 중복됨 → 확인: grep -n "ros" ~/.bashrc
```

```bash
source ~/.bashrc
# [무엇] 방금 수정한 .bashrc를 현재 터미널에 즉시 반영
# [왜]   새 터미널을 열지 않고도 바로 적용 확인
```

---

## D. 로케일 (경고 해결)

처음 `~sudo`로 오타가 나서 로케일 단계가 빠졌고, 그 결과 `setlocale: cannot change locale (en_US.UTF-8)` 경고가 떴음.

```bash
sudo apt install -y locales
# [무엇] 로케일 도구 패키지 설치
# [왜]   로케일 생성 명령(locale-gen)을 쓰기 위한 준비
```
```bash
sudo locale-gen en_US en_US.UTF-8
# [무엇] en_US.UTF-8 언어/인코딩 데이터 생성
# [왜]   경고의 원인: 이 파일이 시스템에 없었음. ROS2는 UTF-8을 전제로 함
```
```bash
sudo update-locale LC_ALL=en_US.UTF-8 LANG=en_US.UTF-8
# [무엇] 시스템 기본 로케일을 UTF-8로 지정 (재접속 후에도 유지)
```
```bash
export LANG=en_US.UTF-8
# [무엇] 지금 열린 터미널에만 즉시 적용 (위 설정은 새 세션부터 반영되므로)
# [확인] 터미널 새로 열었을 때 setlocale 경고가 안 나오면 해결
```

---

## E. 동작 확인 (ros2 CLI)

### E-1. 설치 확인
```bash
ros2
# [무엇] ros2 명령 도움말 출력
# [왜]   설치 + 환경 적용(C-1)이 모두 맞아야 도움말이 나옴
# [확인] Commands 목록(run, topic, node...)이 보이면 성공
```

### E-2. 통신 테스트 (터미널 2개 필요)
```bash
# 터미널 1: 끄지 말고 유지
ros2 run demo_nodes_cpp talker
# [무엇] demo_nodes_cpp 패키지의 talker 노드를 실행 → 'Hello World: N'을 /chatter 토픽으로 발행
# [왜]   발행 쪽이 살아 있어야 노드·토픽이 목록에 나타남
# [주의] Ctrl+C로 끄면 /talker 노드와 /chatter 토픽이 사라짐 (이전에 node list가 비었던 원인)
```
```bash
# 터미널 2
ros2 node list
# [무엇] 지금 실행 중인 노드 목록. 확인: /talker
ros2 topic list
# [무엇] 현재 존재하는 토픽 목록. 확인: /chatter (기본 /parameter_events, /rosout은 항상 있음)
ros2 topic echo /chatter
# [무엇] /chatter에 흐르는 메시지를 화면에 출력
# [왜]   발행된 데이터가 실제로 오가는지 눈으로 확인
ros2 run demo_nodes_cpp listener
# [무엇] 구독 노드 실행 → 'I heard: [Hello World: N]' 출력되면 통신 정상
```

### E-3. 노드 이름 바꿔서 실행
```bash
ros2 run demo_nodes_cpp talker --ros-args -r __node:=my_talker
# [무엇] 실행 시 노드 이름을 my_talker로 덮어씀 (-r = remap)
# [왜]   같은 노드를 여러 개 띄울 때 이름 충돌 방지
```

---

## F. 워크스페이스 빌드 (colcon)

### F-1. 빌드 작업 파일 위치
```
robot_ws/
├── .vscode/
│   ├── tasks.json      ← 빌드 버튼 설정 (반드시 .vscode 안에)
│   └── settings.json   ← 내용은 확인 안 됨
└── src/                ← 패키지(소스코드)를 넣는 곳
```
- tasks.json을 robot_ws 바로 아래에 두면 VS Code가 인식 못 함 → .vscode 안으로 이동해서 해결

### F-2. 빌드 실행
```bash
colcon build --symlink-install
# [무엇] src 안의 패키지를 빌드하고 install/에 설치
#        --symlink-install: 복사 대신 링크 → 파이썬 코드 수정이 재빌드 없이 반영 (C++은 재빌드 필요)
# [왜]   내가 만든 패키지를 ros2 run으로 실행하려면 빌드가 필요
# [확인] 'Summary: 0 packages finished'는 src가 비어서 정상 (패키지 1개 추가하면 1로 바뀜)
```
- VS Code에서 실행: `Ctrl+Shift+P` → `Tasks: Run Build Task`
- `Ctrl+Shift+B`는 삼성 빅스비와 겹쳐서 단축키 변경 또는 메뉴 사용

### F-3. 빌드 결과 폴더
| 폴더 | 의미 |
|------|------|
| `build/` | 빌드 중간 산출물 |
| `install/` | 실행에 쓰이는 결과물 (setup.bash 포함) |
| `log/` | 빌드 기록 (실패 원인 확인용) |

```bash
source ~/robot_ws/install/setup.bash
# [무엇] 내가 빌드한 패키지를 현재 터미널에 등록
# [왜]   이걸 해야 내가 만든 패키지를 ros2 run으로 찾을 수 있음 (아직 .bashrc에는 안 넣음)
```

---

## G. VS Code 확장

| 확장 | 상태 |
|------|------|
| ROS (Microsoft) | 지원 종료 → 설치하지 말 것 |
| Robotics Developer Environment (Hand Robotics) | 대체품으로 설치 (WSL: Ubuntu에 설치) |
| Python, C/C++, CMake Tools | 기본으로 같이 설치 |

---

## H. 검토 결과 (이번에 겪은 문제 모음)

| 문제 | 원인 | 해결 |
|------|------|------|
| `~sudo: command not found` | 프롬프트의 `~`가 명령에 딸려 들어감 | `sudo`부터 입력 |
| `setlocale` 경고 | 로케일 단계 누락 | D 단계 실행 |
| `Unable to locate package ros-humble-*` | 네 환경은 Lyrical | `ros-lyrical-*`로 교체 |
| `node list` 빈 화면 | talker 종료됨 | talker 켜둔 채 다른 터미널에서 조회 |
| 빌드 작업이 안 보임 | tasks.json 위치 틀림 | `.vscode/` 안으로 이동 |
| `Ctrl+Shift+B` 빅스비 실행 | 삼성 단축키 충돌 | 메뉴/명령 팔레트 사용 |
| ROS 확장 경고 | Microsoft ROS 확장 지원 종료 | Robotics Developer Environment 사용 |

## I. 남은 확인 항목

- [ ] talker/listener 통신 확인 (E-2)
- [ ] `grep -n "ros" ~/.bashrc`로 source 줄 중복 확인
- [ ] `src`에 테스트 패키지 만들어 `Summary: 1 package finished` 확인
- [ ] `~/robot_ws/install/setup.bash`를 .bashrc에 추가할지 결정
