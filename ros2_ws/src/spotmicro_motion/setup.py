from setuptools import setup

package_name = 'spotmicro_motion'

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
    maintainer='arekp',
    maintainer_email='arekp@users.noreply.github.com',
    description='Ruchy nogi SpotMicro',
    license='TODO: wybierz licencję',
    entry_points={
        'console_scripts': [
            'foot_updown = spotmicro_motion.foot_updown:main',
            'air_step = spotmicro_motion.air_step:main',
        ],
    },
)
