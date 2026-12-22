from glob import glob

from setuptools import setup

package_name = 'eyes_camera'

setup(
    name=package_name,
    version='0.1.0',
    packages=[package_name],
    data_files=[
        ('share/ament_index/resource_index/packages', ['resource/' + package_name]),
        ('share/' + package_name, ['package.xml']),
        ('share/' + package_name + '/config', glob('config/*.yaml')),
        ('share/' + package_name + '/launch', glob('launch/*.py')),
    ],
    install_requires=['setuptools'],
    zip_safe=True,
    maintainer='Prosthetic Eyes',
    maintainer_email='todo@example.com',
    description='Eye cameras: Argus (CSI) via GStreamer, V4L2 fallback, video-file source.',
    license='MIT',
    tests_require=['pytest'],
    entry_points={'console_scripts': [
        'eye_camera = eyes_camera.camera_node:main',
        'calibrate_eye = eyes_camera.calibrate:main',
    ]},
)
