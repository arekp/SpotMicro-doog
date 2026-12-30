from setuptools import setup

package_name = 'spotmicro_kinematics'

setup(
    name=package_name,
    version='0.1.0',
    packages=[package_name],
    data_files=[
        ('share/ament_index/resource_index/packages', ['resource/' + package_name]),
        ('share/' + package_name, ['package.xml']),
        ('share/' + package_name + '/config', ['config/leg_geometry.yaml']),
    ],
    install_requires=['setuptools'],
    zip_safe=True,
    maintainer='arekp',
    maintainer_email='arekp@users.noreply.github.com',
    description='Obliczenia kątów nogi SpotMicro z położenia stopy',
    license='TODO: wybierz licencję',
    entry_points={
        'console_scripts': ['leg_angles = spotmicro_kinematics.leg_angles:main'],
    },
)
