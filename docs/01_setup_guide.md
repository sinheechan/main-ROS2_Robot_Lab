# ROS2 설치 · 환경 세팅 가이드 (Ubuntu 기본 설정부터)

> 기준: Windows + WSL2 Ubuntu 26.04 (resolute) + ROS2 Lyrical Luth(LTS) + VS Code
> 22.04 + Humble이면 `lyrical`을 `humble`로 바꿔서 따라 하면 됨 (패키지명 `ros-<배포판>-*`가 달라서)
> 표기: `# [무엇]` 이 명령이 하는 일 / `# [왜]` 이 명령을 치는 이유 / `# [확인]` 성공 판별법

**전체 순서**: ① Ubuntu 준비 → ② 기본 도구 → ③ 로케일 → ④ ROS 저장소 등록 → ⑤ ROS2 설치 → ⑥ 환경 적용 → ⑦ 동작 테스트 → ⑧ 워크스페이스 → ⑨ VS Code → ⑩ 첫 패키지 빌드

---

## 입력 전 필수 주의 3가지

1. 프롬프트(`gmlck@Heechan:~$`)의 `~`, `$`는 명령이 아님. **`sudo`부터** 입력 (`~sudo`로 치면 "command not found")
2. 복사한 명령은 한 줄씩 실행하고 결과를 확인한 뒤 다음으로
3. `sudo` 비밀번호를 입력할 때는 화면에 아무것도 안 보이는 게 정상

---

## ① Ubuntu 준비 (Windows 쪽, PowerShell)

### 1-1. WSL + Ubuntu 설치
```powershell
# [무엇] 윈도우 안에 리눅스(Ubuntu)를 설치. 관리자 권한 PowerShell에서 실행
# [왜]   ROS2는 리눅스(Ubuntu)에서 가장 안정적으로 동작. 윈도우를 지우지 않고 같이 쓰는 방법
wsl --install -d Ubuntu

# [무엇] 설치 가능한 배포판 목록 확인 (원하는 버전이 있는지 볼 때)
wsl --list --online

# [확인] 설치 후 재부팅 → Ubuntu 창이 열리면 사용자 이름·비밀번호 생성 (이 비밀번호가 sudo 비밀번호)
```
- 이미 Ubuntu가 있으면 이 단계는 건너뜀

### 1-2. 버전 확인 (Ubuntu 터미널)
```bash
# [무엇] 현재 Ubuntu 버전 정보 출력
# [왜]   ROS2 배포판은 Ubuntu 버전과 짝이 정해져 있어서 먼저 확인해야 함
lsb_release -a
# [확인] 26.04 (resolute) → ROS2 Lyrical / 22.04 (jammy) → Humble
```

---

## ② Ubuntu 기본 설정 · 기본 도구

### 2-1. 패키지 목록 갱신 + 업그레이드
```bash
# [무엇] 설치 가능한 패키지 목록을 최신으로 받음 (&& = 앞이 성공하면 뒤 실행)
sudo apt update

# [무엇] 이미 설치된 패키지를 새 버전으로 올림. -y = 확인 질문에 자동 yes
# [왜]   낡은 상태에서 설치하면 의존성 충돌이 날 수 있어서 시작 전에 정리
sudo apt upgrade -y
# [확인] 'Not Upgrading: N'은 Ubuntu가 단계적으로 배포 중이라 보류된 것. 에러 아님
```

### 2-2. 기본 도구 설치
```bash
# [무엇] 아래 도구를 한 번에 설치
#   curl, wget : 인터넷에서 파일 내려받기
#   git        : 코드 버전 관리
#   build-essential : C/C++ 컴파일러(gcc, make) 묶음
#   software-properties-common : 저장소 추가 명령(add-apt-repository) 제공
# [왜] 다음 단계(ROS 저장소 등록)와 이후 C++ 빌드에 필요
sudo apt install -y curl wget git build-essential software-properties-common
```

---

## ③ 로케일 (언어 · 글자 규칙)

**기능**: ROS2는 UTF-8 글자 규칙을 전제로 만들어짐. 없으면 `setlocale: cannot change locale (en_US.UTF-8)` 경고가 나고 빌드 중 글자 깨짐이 날 수 있음.

```bash
# [무엇] 로케일 도구 설치
sudo apt install -y locales

# [무엇] en_US.UTF-8 데이터 파일 생성
# [왜]   경고의 직접 원인이 이 파일이 없는 것
sudo locale-gen en_US en_US.UTF-8

# [무엇] 시스템 기본 언어를 UTF-8로 지정 (재접속 후에도 유지)
sudo update-locale LC_ALL=en_US.UTF-8 LANG=en_US.UTF-8

# [무엇] 지금 열린 터미널에 즉시 적용 (위 설정은 새 세션부터 반영되므로)
export LANG=en_US.UTF-8

# [확인] 터미널을 닫고 새로 열었을 때 setlocale 경고가 없으면 성공
```

---

## ④ ROS 저장소 등록

**기능**: Ubuntu 기본 저장소에는 ROS2가 없음. ROS 공식 저장소를 apt에 등록해야 `apt install ros-...`가 가능.

```bash
# [무엇] universe 저장소 활성화 (ROS2 의존 패키지 일부가 여기 들어 있음)
sudo add-apt-repository universe

# [무엇] ROS 공식 서명 키 다운로드 → /usr/share/keyrings 에 저장
#   -s 조용히, -S 에러만 표시, -L 리다이렉트 따라가기, -o 저장 경로
# [왜]   받는 패키지가 위조되지 않았는지 검증하는 용도
sudo curl -sSL https://raw.githubusercontent.com/ros/rosdistro/master/ros.key -o /usr/share/keyrings/ros-archive-keyring.gpg

# [무엇] apt가 참조하는 저장소 목록 파일에 ROS2 저장소 주소를 한 줄 등록
#   $(dpkg --print-architecture)       : CPU 종류(amd64 등) 자동 입력
#   $(. /etc/os-release && echo $UBUNTU_CODENAME) : 우분투 코드명(resolute, jammy 등) 자동 입력
#   signed-by : 위에서 받은 키로 서명 검증
echo "deb [arch=$(dpkg --print-architecture) signed-by=/usr/share/keyrings/ros-archive-keyring.gpg] http://packages.ros.org/ros2/ubuntu $(. /etc/os-release && echo $UBUNTU_CODENAME) main" | sudo tee /etc/apt/sources.list.d/ros2.list > /dev/null

# [무엇] 새 저장소 정보 반영
sudo apt update
# [확인] 'Hit: ... packages.ros.org/ros2/ubuntu resolute InRelease' 줄이 보이면 등록 성공
```

---

## ⑤ ROS2 설치

**기능**: ROS2 본체와 개발·빌드 도구를 설치.

```bash
# [무엇] ROS2 본체 설치
#   ros-lyrical-desktop : ROS2 + RViz(시각화) + 데모 노드 + 튜토리얼
#   ros-dev-tools       : 빌드·개발 도구 묶음 (colcon, rosdep 등 포함)
#   python3-colcon-common-extensions : colcon 빌드 도구 확장
# [왜] 이게 실제 ROS2. 용량이 커서 몇 분 걸림
sudo apt install -y ros-lyrical-desktop ros-dev-tools python3-colcon-common-extensions

# [참고] 명령이 "Unable to locate package"로 실패하면
#   ① 배포판 이름 오타 (lyrical / humble) ② ④단계의 apt update 누락 ③ 해당 Ubuntu에서 미지원 패키지
```
- 선택(rqt 도구): `sudo apt install -y ros-lyrical-rqt ros-lyrical-rqt-common-plugins`
  - rqt는 GUI라 WSL에서 창이 뜨려면 WSLg가 필요함 (환경에 따라 다름, 확인 안 됨)

---

## ⑥ 환경 적용 (가장 많이 빠뜨리는 단계)

**기능**: 설치만으로는 `ros2` 명령의 위치를 터미널이 모름. 환경 파일을 불러와야 동작.

```bash
# [무엇] ROS2 경로·환경변수를 현재 터미널에 적용
# [왜]   새 터미널을 열 때마다 필요 (아래 자동화를 하면 생략 가능)
source /opt/ros/lyrical/setup.bash
```
```bash
# [무엇] 위 명령을 ~/.bashrc 맨 끝에 한 줄 추가
#   >> 는 덧붙이기 / > 는 전체 덮어쓰기라 절대 > 로 쓰면 안 됨
# [왜]   .bashrc는 터미널 시작 때 자동 실행되므로 매번 source 안 쳐도 됨
echo "source /opt/ros/lyrical/setup.bash" >> ~/.bashrc

# [무엇] 방금 수정한 .bashrc를 현재 터미널에 즉시 반영
source ~/.bashrc

# [무엇] 중복으로 들어갔는지 확인 (같은 줄이 2번 이상이면 nano ~/.bashrc 로 열어 하나만 남김)
grep -n "ros" ~/.bashrc
```
```bash
# [선택] ROS_DOMAIN_ID : 같은 네트워크의 다른 ROS2 장비와 통신이 섞이지 않게 분리하는 번호(0~101)
# [왜]   여러 사람이 같은 공유기에서 ROS2를 쓰면 서로의 토픽이 보일 수 있음
echo "export ROS_DOMAIN_ID=30" >> ~/.bashrc
```
```bash
# [무엇] 환경이 제대로 적용됐는지 확인
printenv | grep ROS
# [확인] ROS_DISTRO=lyrical 등이 보이면 성공
```

---

## ⑦ 동작 테스트 (통신 확인)

**기능**: 설치가 정상이고 노드끼리 통신이 되는지 확인. **터미널 2개**가 필요.

```bash
# [무엇] ros2 명령 도움말 출력
# [확인] Commands 목록(run, topic, node...)이 나오면 설치 + 환경 적용 성공
ros2
```
```bash
# ── 터미널 1 : 끄지 말고 유지 ──
# [무엇] talker 노드 실행 → 'Hello World: N' 메시지를 /chatter 토픽으로 계속 발행
# [주의] Ctrl+C로 끄면 노드와 토픽이 사라짐 (끈 뒤 node list를 치면 빈 화면이 정상)
ros2 run demo_nodes_cpp talker
```
```bash
# ── 터미널 2 ──
# [무엇] listener 노드 실행 → /chatter를 구독해서 받은 메시지를 출력
# [확인] 'I heard: [Hello World: N]'이 나오면 토픽 통신 정상
ros2 run demo_nodes_cpp listener
```
```bash
# ── 터미널 3 (또는 listener 대신) : 구조 들여다보기 ──
ros2 node list             # [무엇] 실행 중인 노드 목록 → /talker, /listener
ros2 topic list            # [무엇] 존재하는 토픽 목록 → /chatter (기본: /parameter_events, /rosout)
ros2 topic echo /chatter   # [무엇] 토픽에 흐르는 메시지를 그대로 출력
```

---

## ⑧ 워크스페이스 (내 작업 폴더)

**기능**: 내가 만드는 패키지(코드)를 모아두고 빌드하는 전용 폴더. 시스템 ROS2는 건드리지 않아 안전.

```bash
# [무엇] 작업 폴더와 소스 폴더를 한 번에 생성 (-p = 중간 폴더까지)
# [왜]   src 는 내 패키지 소스를 넣는 정해진 위치
mkdir -p ~/robot_ws/src

# [무엇] 워크스페이스 최상위로 이동
# [왜]   colcon build는 반드시 src의 상위 폴더(robot_ws)에서 실행해야 함
cd ~/robot_ws

# [무엇] 빌드
#   --symlink-install : 복사 대신 링크로 설치 → 파이썬 코드 수정이 재빌드 없이 반영
#                       (C++은 컴파일이 필요해 재빌드 해야 함)
colcon build --symlink-install
# [확인] 'Summary: 0 packages finished'는 src가 비어서 나오는 정상 결과
#        build/ install/ log/ 폴더가 생기면 성공

# [무엇] 내가 빌드한 패키지를 현재 터미널에 등록
source install/setup.bash

# [무엇] 새 터미널에서도 자동 인식되게 .bashrc에 등록 (⑥의 ROS2 source 줄 아래에 위치)
echo "source ~/robot_ws/install/setup.bash" >> ~/.bashrc
```

### alias (선택: 자주 치는 긴 명령을 짧게)
```bash
# [무엇] 여러 줄을 한 번에 ~/.bashrc 끝에 추가 (cat >> 파일 << 'EOF' ... EOF)
cat >> ~/.bashrc << 'EOF'
alias cw='cd ~/robot_ws'                                    # cw : 워크스페이스로 이동
alias cs='cd ~/robot_ws/src'                                # cs : 소스 폴더로 이동
alias cb='cd ~/robot_ws && colcon build --symlink-install'  # cb : 이동 + 빌드
alias sb='source ~/.bashrc'                                 # sb : 설정 다시 불러오기
EOF
source ~/.bashrc
```

---

## ⑨ VS Code 연결 (WSL)

**기능**: 코드 작성 · 빌드 · 오류 확인을 한 화면에서 처리.

### 9-1. 설치와 연결
1. Windows에 VS Code 설치
2. VS Code 확장 **WSL**(Microsoft) 설치
3. Ubuntu 터미널에서 워크스페이스를 연다
```bash
cd ~/robot_ws
# [무엇] 현재 폴더를 VS Code로 열기. WSL에서 치면 왼쪽 아래에 'WSL: Ubuntu'가 표시됨
# [왜]   폴더 단위로 열어야 .vscode/ 설정(tasks.json 등)이 적용됨
code .
```

### 9-2. 확장 설치 ('WSL: Ubuntu에 설치' 로 설치해야 인식됨)
| 확장 | 용도 | 비고 |
|------|------|------|
| Python | 파이썬 자동완성·디버깅 | 필수 |
| C/C++ | C++ 자동완성·디버깅 | 필수 |
| CMake Tools | C++ 빌드 설정 지원 | C++ 쓸 때 |
| **Robotics Developer Environment** | ROS 인식·지원 | Microsoft의 **ROS 확장은 지원 종료**라 이걸로 대체 |

### 9-3. 빌드 버튼 설정 (`.vscode/tasks.json`)
```
robot_ws/
├── .vscode/            ← 점(.)으로 시작하는 폴더를 직접 생성
│   └── tasks.json      ← 반드시 이 안에 (robot_ws 바로 아래에 두면 인식 안 됨)
└── src/
```
```jsonc
{
  "version": "2.0.0",
  "tasks": [
    {
      "label": "colcon build",                     // 작업 이름 (메뉴에 표시됨)
      "type": "shell",                             // 터미널 명령으로 실행
      "command": "colcon build --symlink-install", // 실제 실행할 명령
      "group": { "kind": "build", "isDefault": true } // 기본 빌드 작업으로 지정
    }
  ]
}
```
- 실행: `Ctrl+Shift+P` → `Tasks: Run Build Task`, 또는 상단 `터미널` → `빌드 작업 실행...`
- `Ctrl+Shift+B`는 삼성 노트북에서 빅스비와 겹칠 수 있어 메뉴 방식이 안전
- 확인: 아래 터미널에 `Summary: 0 packages finished`가 나오면 정상

---

## ⑩ 첫 패키지 만들어서 빌드 확인

**기능**: 빌드 환경 전체가 맞게 세팅됐는지, `Summary: 1 package finished`로 최종 확인.

```bash
# [무엇] 소스 폴더로 이동
cd ~/robot_ws/src

# [무엇] 파이썬 패키지 뼈대 생성
#   --build-type ament_python : 파이썬용 빌드 방식 (C++은 ament_cmake)
#   my_first_pkg              : 패키지 이름 (소문자·밑줄)
ros2 pkg create --build-type ament_python my_first_pkg

# [무엇] 워크스페이스로 돌아가 빌드
cd ~/robot_ws
colcon build --symlink-install
# [확인] 'Summary: 1 package finished' 가 나오면 전체 세팅 성공

# [무엇] 내가 만든 패키지가 ROS2에 등록됐는지 확인
source install/setup.bash
ros2 pkg list | grep my_first_pkg
# [확인] my_first_pkg 가 출력되면 성공
```

---

## 문제 해결

| 증상 | 원인 | 해결 |
|------|------|------|
| `~sudo: command not found` | 프롬프트의 `~`가 명령에 딸려 들어감 | `sudo`부터 입력 |
| `setlocale ... cannot change locale` | ③ 로케일 단계 누락 | ③ 실행 후 터미널 재시작 |
| `ros2: command not found` | ⑥ source 누락 | `source /opt/ros/lyrical/setup.bash` |
| `Unable to locate package ros-humble-*` | 배포판 이름이 Ubuntu 버전과 안 맞음 | 26.04는 `lyrical`로 교체 |
| `node list`가 빈 화면 | talker를 Ctrl+C로 종료함 | talker 켜둔 채 다른 터미널에서 조회 |
| 빌드 작업이 안 보임 | tasks.json이 `.vscode/` 밖에 있음 | `.vscode/` 안으로 이동 |
| `Ctrl+Shift+B`가 빅스비 실행 | 삼성 단축키 충돌 | 메뉴 또는 명령 팔레트로 실행 |
| ROS 확장에 "더 이상 사용되지 않음" | Microsoft ROS 확장 지원 종료 | Robotics Developer Environment 사용 |
| 설치 중 다운로드 에러 | 네트워크 불안정 | `sudo apt update` 후 같은 명령 재실행 |

## 최종 체크리스트

- [ ] `lsb_release -a`로 Ubuntu 버전 확인
- [ ] `apt update`에서 `packages.ros.org ... Hit` 확인
- [ ] `printenv | grep ROS`에서 `ROS_DISTRO=lyrical` 확인
- [ ] talker/listener 통신 확인
- [ ] `~/robot_ws` 빌드 성공, `build install log` 생성
- [ ] 새 터미널에서 `ros2`가 바로 동작 (.bashrc 자동 적용)
- [ ] VS Code에서 빌드 작업 실행 성공
- [ ] 첫 패키지 `Summary: 1 package finished`
