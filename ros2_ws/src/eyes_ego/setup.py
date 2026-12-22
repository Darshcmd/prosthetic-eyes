from setuptools import setup

package_name = 'eyes_ego'

setup(
    name=package_name,
    version='0.1.0',
    packages=[package_name],
    data_files=[
        ('share/ament_index/resource_index/packages', ['resource/' + package_name]),
        ('share/' + package_name, ['package.xml']),

    ],
    install_requires=['setuptools'],
    zip_safe=True,
    maintainer='Prosthetic Eyes',
    maintainer_email='todo@example.com',
    description='EGO research core: memory, world models, information-gain gaze planner, person follow, simulator.',
    license='MIT',
    tests_require=['pytest'],
    entry_points={'console_scripts': [
        'memory_node = eyes_ego.memory_node:main',
        'gaze_planner_node = eyes_ego.gaze_planner_node:main',
        'sim_node = eyes_ego.sim_node:main',
        'person_follow_node = eyes_ego.person_follow_node:main',
        'cupgame_table = eyes_ego.cupgame:main',
        'train_world_model_b = eyes_ego.world_model_gru:main',
    ]},
)
