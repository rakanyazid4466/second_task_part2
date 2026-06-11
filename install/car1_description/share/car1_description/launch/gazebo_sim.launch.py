import os
from os import pathsep
from pathlib import Path
from ament_index_python.packages import get_package_share_directory
from launch import LaunchDescription
from launch.actions import DeclareLaunchArgument, IncludeLaunchDescription, TimerAction, SetEnvironmentVariable
from launch.launch_description_sources import PythonLaunchDescriptionSource
from launch.substitutions import LaunchConfiguration, Command
from launch_ros.actions import Node
from launch_ros.parameter_descriptions import ParameterValue

def generate_launch_description():
    pkg_name = "car1_description"
    pkg_share = get_package_share_directory(pkg_name)
    use_sim_time = LaunchConfiguration("use_sim_time", default="true")
    
    meshes_path = os.path.join(pkg_share, 'meshes')
    model_path = str(Path(pkg_share).parent.resolve())
    
    gazebo_resource_path = SetEnvironmentVariable(
        "GZ_SIM_RESOURCE_PATH",
        model_path + pathsep + meshes_path
    )
    
    declare_use_sim_time = DeclareLaunchArgument(
        "use_sim_time",
        default_value="true",
        description="Use simulation clock",
    )
    
    xacro_file = os.path.join(pkg_share, "urdf", "robot.urdf.xacro")
    
    robot_description = ParameterValue(
        Command([
            "bash -c '",
            f"xacro {xacro_file} | ",
            f"sed \"s|package://car1_description/meshes/|file://{meshes_path}/|g\"",
            "'"
        ]),
        value_type=str
    )
    
    robot_state_publisher = Node(
        package="robot_state_publisher",
        executable="robot_state_publisher",
        name="robot_state_publisher",
        output="screen",
        parameters=[{
            "robot_description": robot_description,
            "use_sim_time": use_sim_time,
        }],
    )
    
    world_file = os.path.join(
        get_package_share_directory("turtlebot3_gazebo"),
        "worlds",
        "turtlebot3_house.world"
    )
    
    gz_sim = IncludeLaunchDescription(
        PythonLaunchDescriptionSource(
            os.path.join(
                get_package_share_directory("ros_gz_sim"),
                "launch",
                "gz_sim.launch.py",
            )
        ),
        launch_arguments={"gz_args": world_file + " -r"}.items(),
    )
    
    spawn_entity = TimerAction(
        period=5.0,
        actions=[Node(
            package="ros_gz_sim",
            executable="create",
            name="spawn_entity",
            output="screen",
            arguments=[
                "-topic", "robot_description",
                "-name", "car1",
                "-x", "0.5",
                "-y", "0.5",
                "-z", "0.3",
            ],
        )]
    )
    
    bridge_config = os.path.join(pkg_share, "config", "ros_gz_bridge.yaml")
    ros_gz_bridge = Node(
        package="ros_gz_bridge",
        executable="parameter_bridge",
        name="ros_gz_bridge",
        output="screen",
        parameters=[{"config_file": bridge_config}],
    )
    
    return LaunchDescription([
        gazebo_resource_path,
        declare_use_sim_time,
        robot_state_publisher,
        gz_sim,
        spawn_entity,
        ros_gz_bridge,
    ])