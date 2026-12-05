"""Publish the B2W robot description and TF tree with robot_state_publisher.

Bringup and simulation packages can include this file.
"""

from launch import LaunchDescription
from launch.actions import DeclareLaunchArgument
from launch.substitutions import (
    Command,
    FindExecutable,
    LaunchConfiguration,
    PathJoinSubstitution,
)
from launch_ros.actions import Node
from launch_ros.parameter_descriptions import ParameterValue
from launch_ros.substitutions import FindPackageShare


def generate_launch_description():
    model = LaunchConfiguration('model')
    use_sim_time = LaunchConfiguration('use_sim_time')
    joint_states_topic = LaunchConfiguration('joint_states_topic')

    robot_description = ParameterValue(
        Command([FindExecutable(name='xacro'), ' ', model]), value_type=str)

    return LaunchDescription([
        DeclareLaunchArgument(
            'model',
            default_value=PathJoinSubstitution(
                [FindPackageShare('b2w_description'), 'urdf', 'b2w.urdf.xacro']),
            description='Path to the robot xacro or URDF file.'),
        DeclareLaunchArgument(
            'use_sim_time',
            default_value='false',
            description='Use the simulation clock (/clock) instead of wall time.'),
        DeclareLaunchArgument(
            'joint_states_topic',
            default_value='joint_states',
            description='Topic to read joint states from, e.g. /isaac_joint_states.'),

        Node(
            package='robot_state_publisher',
            executable='robot_state_publisher',
            output='screen',
            parameters=[{
                'robot_description': robot_description,
                'use_sim_time': use_sim_time,
            }],
            remappings=[('joint_states', joint_states_topic)]),
    ])
