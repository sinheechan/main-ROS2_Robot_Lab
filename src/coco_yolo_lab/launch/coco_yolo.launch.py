import os

from ament_index_python.packages import get_package_share_directory  # 설치된 패키지 폴더 찾기
from launch import LaunchDescription
from launch_ros.actions import Node


def generate_launch_description():
    # install/coco_yolo_lab/share/coco_yolo_lab/config/params.yaml 경로 계산
    # 왜 src 경로를 직접 안 쓰나: 실행은 install 폴더 기준이라, 다른 PC에서도 경로가 맞도록
    params = os.path.join(
        get_package_share_directory('coco_yolo_lab'), 'config', 'params.yaml'
    )

    return LaunchDescription([
        # Node(패키지, 실행이름, 노드이름, 파라미터파일, 로그를 화면에 출력)
        Node(package='coco_yolo_lab', executable='decision_node',
             name='decision_node', parameters=[params], output='screen'),
        Node(package='coco_yolo_lab', executable='yolo_detector',
             name='yolo_detector', parameters=[params], output='screen'),
        Node(package='coco_yolo_lab', executable='image_publisher',
             name='image_publisher', parameters=[params], output='screen'),
    ])
