import os
from glob import glob                        # 폴더 안 파일을 패턴(*.yaml)으로 찾기
from setuptools import find_packages, setup

package_name = 'coco_yolo_lab'

setup(
    name=package_name,
    version='0.0.1',
    packages=find_packages(exclude=['test']),  # 안쪽 coco_yolo_lab/ 파이썬 폴더를 찾아 설치
    data_files=[
        # ROS2가 이 패키지를 찾을 수 있게 하는 표식 (자동 생성 내용)
        ('share/ament_index/resource_index/packages', ['resource/' + package_name]),
        ('share/' + package_name, ['package.xml']),
        # launch/*.launch.py → install/.../share/coco_yolo_lab/launch/
        (os.path.join('share', package_name, 'launch'), glob('launch/*.launch.py')),
        # config/*.yaml → install/.../share/coco_yolo_lab/config/
        (os.path.join('share', package_name, 'config'), glob('config/*.yaml')),
    ],
    install_requires=['setuptools'],
    zip_safe=True,
    maintainer='gmlck',
    maintainer_email='gmlck@todo.todo',
    description='COCO + YOLO ROS2 실습',
    license='Apache-2.0',
    entry_points={
        'console_scripts': [
            # 형식: '실행이름 = 패키지.파일이름:함수이름'
            'image_publisher = coco_yolo_lab.image_publisher:main',
            'yolo_detector = coco_yolo_lab.yolo_detector:main',
            'decision_node = coco_yolo_lab.decision_node:main',
        ],
    },
)
