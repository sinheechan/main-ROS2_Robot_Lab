import os

from ament_index_python.packages import get_package_share_directory  # 설치된 패키지 폴더 찾기
from launch import LaunchDescription
from launch_ros.actions import Node


def generate_launch_description():
    # install/tum_yolo_lab/share/tum_yolo_lab/config/params.yaml
    params = os.path.join(get_package_share_directory('tum_yolo_lab'), 'config', 'params.yaml')

    # 받는 쪽부터 켜지도록 판단 → 인식 → 카메라 순서로 나열
    return LaunchDescription([
        Node(package='tum_yolo_lab', executable='decision_node',
             name='decision_node', parameters=[params], output='screen'),
        Node(package='tum_yolo_lab', executable='yolo_detector',
             name='yolo_detector', parameters=[params], output='screen'),
        Node(package='tum_yolo_lab', executable='rgbd_publisher',
             name='rgbd_publisher', parameters=[params], output='screen'),
    ])
