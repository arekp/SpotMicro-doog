import os

from ament_index_python.packages import get_package_share_directory
from launch import LaunchDescription
from launch.actions import DeclareLaunchArgument
from launch.substitutions import LaunchConfiguration
from launch_ros.actions import Node
from launch_ros.parameter_descriptions import ParameterValue


def generate_launch_description():
    config = os.path.join(
        get_package_share_directory('spotmicro_servo'), 'config', 'servos.yaml')
    return LaunchDescription([
        DeclareLaunchArgument(
            'dry_run', default_value='true',
            description='true: bez sprzętu, false: sygnał trafia do PCA9685'),
        DeclareLaunchArgument(
            'max_speed', default_value='0.5',
            description='największa prędkość zadawanych ruchów w rad/s'),
        Node(
            package='spotmicro_servo',
            executable='servo_node',
            name='servo_node',
            output='screen',
            parameters=[config, {
                'dry_run': ParameterValue(LaunchConfiguration('dry_run'), value_type=bool),
                'max_speed_rad_s': ParameterValue(
                    LaunchConfiguration('max_speed'), value_type=float),
            }],
        ),
    ])
