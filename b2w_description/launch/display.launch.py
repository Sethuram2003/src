"""Show the B2W in RViz, with sliders to move its joints.

    ros2 launch b2w_description display.launch.py
    ros2 launch b2w_description display.launch.py gui:=false
"""

from launch import LaunchDescription
from launch.actions import DeclareLaunchArgument, IncludeLaunchDescription
from launch.conditions import IfCondition, UnlessCondition
from launch.launch_description_sources import PythonLaunchDescriptionSource
from launch.substitutions import LaunchConfiguration, PathJoinSubstitution
from launch_ros.actions import Node
from launch_ros.substitutions import FindPackageShare


def generate_launch_description():
    pkg_share = FindPackageShare('b2w_description')

    model = LaunchConfiguration('model')
    gui = LaunchConfiguration('gui')
    rviz = LaunchConfiguration('rviz')
    rviz_config = LaunchConfiguration('rviz_config')

    # Standing pose for the joint sliders (0 is outside the calf limits).
    initial_positions = PathJoinSubstitution(
        [pkg_share, 'config', 'initial_positions.yaml'])

    return LaunchDescription([
        DeclareLaunchArgument(
            'model',
            default_value=PathJoinSubstitution([pkg_share, 'urdf', 'b2w.urdf.xacro']),
            description='Path to the robot xacro or URDF file.'),
        DeclareLaunchArgument(
            'gui',
            default_value='true',
            description='Use joint_state_publisher_gui (sliders) instead of '
                        'joint_state_publisher.'),
        DeclareLaunchArgument(
            'rviz',
            default_value='true',
            description='Start RViz.'),
        DeclareLaunchArgument(
            'rviz_config',
            default_value=PathJoinSubstitution([pkg_share, 'rviz', 'display.rviz']),
            description='RViz configuration file.'),

        IncludeLaunchDescription(
            PythonLaunchDescriptionSource(
                PathJoinSubstitution([pkg_share, 'launch', 'description.launch.py'])),
            launch_arguments={'model': model}.items()),

        Node(
            package='joint_state_publisher',
            executable='joint_state_publisher',
            parameters=[initial_positions],
            condition=UnlessCondition(gui)),
        Node(
            package='joint_state_publisher_gui',
            executable='joint_state_publisher_gui',
            parameters=[initial_positions],
            condition=IfCondition(gui)),
        Node(
            package='rviz2',
            executable='rviz2',
            arguments=['-d', rviz_config],
            output='screen',
            condition=IfCondition(rviz)),
    ])
