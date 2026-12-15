#!/usr/bin/env bash
# TUM RGB-D(fr3/walking_xyz) 실습 준비
#   1) ~/datasets/tum 에 데이터셋 다운로드·검증·압축 해제
#   2) 이 저장소의 src/tum_yolo_lab 을 ~/robot_ws/src 로 복사
# 실행: bash ~/main-ROS2_Robot_Lab/scripts/setup_tum_lab.sh
set -e   # 중간에 실패하면 즉시 멈춤 (엉뚱한 상태로 진행 방지)

SEQ="rgbd_dataset_freiburg3_walking_xyz"
DATA_ROOT="$HOME/datasets/tum"
PKG_SRC="$(cd "$(dirname "$0")/.." && pwd)/src/tum_yolo_lab"
PKG_DST="$HOME/robot_ws/src/tum_yolo_lab"

[ -f "$HOME/datasets/models/yolo11n.pt" ] || echo "[경고] ~/datasets/models/yolo11n.pt 없음 → docs/03 5장으로 먼저 받을 것"

echo "=== 데이터셋 ==="
mkdir -p "$DATA_ROOT" && cd "$DATA_ROOT"
if [ -f "$SEQ/rgb.txt" ]; then
  echo "이미 있음, 건너뜀"
else
  wget -c -O "$SEQ.tgz" "https://cvg.cit.tum.de/rgbd/dataset/freiburg3/$SEQ.tgz" \
    || wget -c -O "$SEQ.tgz" "https://vision.in.tum.de/rgbd/dataset/freiburg3/$SEQ.tgz"
  # 서버가 에러 대신 HTML을 주면 여기서 걸러짐
  gzip -t "$SEQ.tgz" || { echo "[에러] 받은 파일이 tgz가 아님 → 다운로드 페이지에서 직접 받을 것"; exit 1; }
  tar -xzf "$SEQ.tgz" && rm -f "$SEQ.tgz"
fi
echo "컬러 $(ls "$SEQ/rgb" | wc -l)장, 깊이 $(ls "$SEQ/depth" | wc -l)장"

echo "=== 패키지 복사 ==="
mkdir -p "$HOME/robot_ws/src"
if [ -d "$PKG_DST" ]; then
  mv "$PKG_DST" "${PKG_DST}_bak_$(date +%Y%m%d_%H%M%S)"   # 기존 것은 지우지 않고 백업
  echo "기존 패키지 백업함"
fi
cp -r "$PKG_SRC" "$PKG_DST"
echo "완료 → cd ~/robot_ws && colcon build --symlink-install --packages-select tum_yolo_lab"
