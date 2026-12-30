from setuptools import setup

package_name = 'spotmicro_servo'

setup(
    name=package_name,
    version='0.1.0',
    packages=[package_name],
    data_files=[
        ('share/ament_index/resource_index/packages', ['resource/' + package_name]),
        ('share/' + package_name, ['package.xml']),
        ('share/' + package_name + '/config', ['config/servos.yaml']),
        ('share/' + package_name + '/launch', ['launch/servo.launch.py']),
    ],
    install_requires=['setuptools'],
    zip_safe=True,
    maintainer='arekp',
    maintainer_email='arekp@users.noreply.github.com',
    description='Sterownik serw SpotMicro na płytce PCA9685',
    license='TODO: wybierz licencję',
    entry_points={
        'console_scripts': ['servo_node = spotmicro_servo.servo_node:main'],
    },
)
