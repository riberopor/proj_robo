import os
from ament_index_python.packages import get_package_share_directory
from launch import LaunchDescription
from launch.actions import IncludeLaunchDescription
from launch.launch_description_sources import PythonLaunchDescriptionSource
from launch_ros.actions import Node

def generate_launch_description():
    # Pega o diretório do próprio pacote
    pkg_dir = get_package_share_directory('my_bot_controller')

    # 1. INCLUI O HARDWARE (Chama o seu arquivo existente)
    # Isso vai ligar: motor, vacuum, battery, ir, robot_state_publisher e lidar
    hardware_bringup = IncludeLaunchDescription(
        PythonLaunchDescriptionSource(
            os.path.join(pkg_dir, 'launch', 'base_hardware.launch.py')
        )
    )

    # 2. INICIA O CÉREBRO (Barata Tonta)
    barata_node = Node(
        package='my_bot_controller',
        executable='barata_tonta',
        name='barata_tonta',
        output='screen'
    )

    return LaunchDescription([
        hardware_bringup,
        barata_node
    ])

