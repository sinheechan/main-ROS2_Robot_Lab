import os
from glob import glob                        # 폴더 안 파일을 패턴(*.yaml)으로 찾기
from setuptools import find_packages, setup

package_name = 'tum_yolo_lab'

setup(
    name=package_name,
    version='0.0.1',
    packages=find_packages(exclude=['test']),  # 안쪽 tum_yolo_lab/ 파이썬 폴더를 설치
    data_files=[
        # ROS2가 이 패키지를 찾게 하는 표식
        ('share/ament_index/resource_index/packages', ['resource/' + package_name]),
        ('share/' + package_name, ['package.xml']),
        # launch/*.launch.py, config/*.yaml 을 install 폴더로 복사
        (os.path.join('share', package_name, 'launch'), glob('launch/*.launch.py')),
        (os.path.join('share', package_name, 'config'), glob('config/*.yaml')),
    ],
    install_requires=['setuptools'],
    zip_safe=True,
    maintainer='gmlck',
    maintainer_email='gmlck@todo.todo',
    description='TUM RGB-D + YOLO ROS2 실습',
    license='Apache-2.0',
    entry_points={
        'console_scripts': [
            # 형식: '실행이름 = 패키지.파일이름:함수이름'
            'rgbd_publisher = tum_yolo_lab.rgbd_publisher:main',
            'yolo_detector = tum_yolo_lab.yolo_detector:main',
            'decision_node = tum_yolo_lab.decision_node:main',
        ],
    },
)
