"""Show the B2W in RViz, with sliders to move its joints.

    ros2 launch b2w_description display.launch.py
    ros2 launch b2w_description display.launch.py gui:=false

With a simulator (such as Isaac Sim) publishing /clock, the joint states and
the odom -> base_link transform. RViz then uses rviz/sim.rviz:

    ros2 launch b2w_description display.launch.py use_sim_time:=true
    ros2 launch b2w_description display.launch.py use_sim_time:=true \\
        joint_states_topic:=/isaac_joint_states
"""

from launch import LaunchDescription
from launch.actions import DeclareLaunchArgument, GroupAction, IncludeLaunchDescription
from launch.conditions import IfCondition, UnlessCondition
from launch.launch_description_sources import PythonLaunchDescriptionSource
from launch.substitutions import LaunchConfiguration, PathJoinSubstitution, PythonExpression
from launch_ros.actions import Node
from launch_ros.substitutions import FindPackageShare


def generate_launch_description():
    pkg_share = FindPackageShare('b2w_description')

    model = LaunchConfiguration('model')
    gui = LaunchConfiguration('gui')
    rviz = LaunchConfiguration('rviz')
    rviz_config = LaunchConfiguration('rviz_config')
    use_sim_time = LaunchConfiguration('use_sim_time')
    joint_states_topic = LaunchConfiguration('joint_states_topic')

    # Standing pose for the joint sliders (0 is outside the calf limits).
    initial_positions = PathJoinSubstitution(
        [pkg_share, 'config', 'initial_positions.yaml'])

    # rviz/sim.rviz when running with a simulator, rviz/display.rviz otherwise.
    default_rviz_config = PathJoinSubstitution([pkg_share, 'rviz', PythonExpression([
        "'sim.rviz' if '", use_sim_time, "'.lower() in ('true', '1') else 'display.rviz'"])])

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
            'use_sim_time',
            default_value='false',
            description='Run with a simulator: use its /clock and joint states, '
                        'and start no joint_state_publisher.'),
        DeclareLaunchArgument(
            'joint_states_topic',
            default_value='joint_states',
            description='Topic robot_state_publisher reads joint states from, '
                        'e.g. /isaac_joint_states.'),
        DeclareLaunchArgument(
            'rviz_config',
            default_value=default_rviz_config,
            description='RViz configuration file. Default: rviz/display.rviz, '
                        'or rviz/sim.rviz with use_sim_time:=true.'),

        IncludeLaunchDescription(
            PythonLaunchDescriptionSource(
                PathJoinSubstitution([pkg_share, 'launch', 'description.launch.py'])),
            launch_arguments={
                'model': model,
                'use_sim_time': use_sim_time,
                'joint_states_topic': joint_states_topic,
            }.items()),

        # Joint states come from the sliders, or from the simulator.
        GroupAction(
            condition=UnlessCondition(use_sim_time),
            actions=[
                Node(
                    package='joint_state_publisher',
                    executable='joint_state_publisher',
                    parameters=[initial_positions],
                    remappings=[('joint_states', joint_states_topic)],
                    condition=UnlessCondition(gui)),
                Node(
                    package='joint_state_publisher_gui',
                    executable='joint_state_publisher_gui',
                    parameters=[initial_positions],
                    remappings=[('joint_states', joint_states_topic)],
                    condition=IfCondition(gui)),
            ]),
        Node(
            package='rviz2',
            executable='rviz2',
            arguments=['-d', rviz_config],
            parameters=[{'use_sim_time': use_sim_time}],
            output='screen',
            condition=IfCondition(rviz)),
    ])
