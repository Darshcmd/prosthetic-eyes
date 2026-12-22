from glob import glob

from setuptools import setup

package_name = 'eyes_bringup'

setup(
    name=package_name,
    version='0.1.0',
    packages=[package_name],
    data_files=[
        ('share/ament_index/resource_index/packages', ['resource/' + package_name]),
        ('share/' + package_name, ['package.xml']),
        ('share/' + package_name + '/launch', glob('launch/*.py')),
        ('share/' + package_name + '/config', glob('config/*.yaml')),
        ('share/' + package_name + '/udev', glob('udev/*')),
    ],
    install_requires=['setuptools'],
    zip_safe=True,
    maintainer='Prosthetic Eyes',
    maintainer_email='todo@example.com',
    description='Launch files (sim and hardware) and udev rule.',
    license='MIT',
    tests_require=['pytest'],
    entry_points={'console_scripts': [

    ]},
)
