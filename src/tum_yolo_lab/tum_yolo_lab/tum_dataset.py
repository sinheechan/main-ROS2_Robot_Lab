"""TUM RGB-D 데이터셋 목록 파일(rgb.txt, depth.txt)을 읽고 컬러-깊이 사진을 짝짓는 함수 모음

ROS2와 무관한 순수 파이썬이라 따로 테스트하기 쉬움.
"""

import bisect
import os


def read_file_list(path):
    """rgb.txt / depth.txt 읽기 → [(시간초, 파일경로), ...]

    파일 형식 (# 으로 시작하는 줄은 설명):
        1341846313.592026 rgb/1341846313.592026.png
    """
    items = []
    base = os.path.dirname(path)
    with open(path, encoding='utf-8') as f:
        for line in f:
            line = line.strip()
            if not line or line.startswith('#'):
                continue
            stamp, rel = line.split()[:2]
            items.append((float(stamp), os.path.join(base, rel)))
    items.sort()
    return items


def associate(rgb_list, depth_list, max_diff=0.02):
    """컬러 사진마다 시간이 가장 가까운 깊이 사진을 짝지음

    왜 필요한가: Kinect 카메라는 컬러와 깊이를 정확히 같은 순간에 찍지 않음.
                 그래서 시간 차가 max_diff 초 이내인 것끼리 한 쌍으로 묶음.
    반환: [(컬러시간, 컬러경로, 깊이경로), ...]
    """
    depth_times = [t for t, _ in depth_list]
    pairs = []
    for t, rgb_path in rgb_list:
        i = bisect.bisect_left(depth_times, t)          # t 가 들어갈 위치 (정렬된 목록에서 빠르게 찾기)
        best = None
        for j in (i - 1, i):                            # 바로 앞, 바로 뒤 후보 중 더 가까운 것
            if 0 <= j < len(depth_times):
                if best is None or abs(depth_times[j] - t) < abs(depth_times[best] - t):
                    best = j
        if best is not None and abs(depth_times[best] - t) <= max_diff:
            pairs.append((t, rgb_path, depth_list[best][1]))
    return pairs


def load_sequence(dataset_dir, max_diff=0.02):
    """데이터셋 폴더 → 짝지어진 프레임 목록"""
    rgb_txt = os.path.join(dataset_dir, 'rgb.txt')
    depth_txt = os.path.join(dataset_dir, 'depth.txt')
    for p in (rgb_txt, depth_txt):
        if not os.path.isfile(p):
            raise FileNotFoundError(f'파일이 없음: {p}')
    return associate(read_file_list(rgb_txt), read_file_list(depth_txt), max_diff)
