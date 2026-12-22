from glob import glob

from setuptools import setup

package_name = 'eyes_perception'

setup(
    name=package_name,
    version='0.1.0',
    packages=[package_name],
    data_files=[
        ('share/ament_index/resource_index/packages', ['resource/' + package_name]),
        ('share/' + package_name, ['package.xml']),
        ('share/' + package_name + '/config', glob('config/*.yaml')),
    ],
    install_requires=['setuptools'],
    zip_safe=True,
    maintainer='Prosthetic Eyes',
    maintainer_email='todo@example.com',
    description='Object detector (YOLO or colour blobs), pixel-to-bearing projection and cup tracker.',
    license='MIT',
    tests_require=['pytest'],
    entry_points={'console_scripts': [
        'detector = eyes_perception.detector_node:main',
        'fovea = eyes_perception.fovea_node:main',
        'cup_tracker = eyes_perception.cup_tracker_node:main',
    ]},
)
