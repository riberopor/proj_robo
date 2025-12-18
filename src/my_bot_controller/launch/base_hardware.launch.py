import os
from ament_index_python.packages import get_package_share_directory
from launch import LaunchDescription
from launch.actions import IncludeLaunchDescription, LogInfo
from launch.launch_description_sources import PythonLaunchDescriptionSource
from launch_ros.actions import Node

def generate_launch_description():
    
    # --- CONFIGURAÇÃO DE NOMES DE PACOTES ---
    # Substitua pelos nomes reais dos seus pacotes se forem diferentes
    description_package = 'my_bot_description'  # Onde está o URDF
    controller_package = 'my_bot_controller'    # Onde estão os scripts (motor, vacuum, etc)
    lidar_package = 'ydlidar_ros2_driver'       # Pacote oficial do YDLidar (ou o nome que você usou)

    # --- OBTENDO DIRETÓRIOS ---
    try:
        desc_pkg_dir = get_package_share_directory(description_package)
        lidar_pkg_dir = get_package_share_directory(lidar_package)
    except Exception as e:
        # Retorna um log de erro se não encontrar os pacotes instalados
        return LaunchDescription([
            LogInfo(msg=f"Erro ao encontrar pacotes: {str(e)}. Verifique se você deu 'colcon build' e 'source install/setup.bash'")
        ])

    # --- LEITURA DO ARQUIVO URDF ---
    urdf_file_path = os.path.join(desc_pkg_dir, 'urdf', 'my_bot.urdf')
    
    # Verificação básica se o arquivo existe
    if not os.path.exists(urdf_file_path):
        print(f"[ERRO] Arquivo URDF não encontrado em: {urdf_file_path}")
        # Em caso de falha, define uma string vazia ou lança erro, 
        # mas aqui vamos tentar prosseguir para ver o erro no log do ROS
    
    with open(urdf_file_path, 'r') as infp:
        robot_desc = infp.read()

    # --- RETORNO DA DESCRIÇÃO DO LAUNCH ---
    return LaunchDescription([
        
        # Log para avisar que iniciou
        LogInfo(msg='Iniciando Hardware do Robô (Motores, Sensores, URDF)...'),

        # 1. DRIVER DOS MOTORES
        Node(
            package=controller_package,
            executable='motor_driver',
            name='motor_driver',
            output='screen'
        ),

        # 2. SISTEMAS DO ASPIRADOR
        Node(
            package=controller_package,
            executable='vacuum',
            name='vacuum',
            output='screen'
        ),
        Node(
            package=controller_package,
            executable='battery',
            name='battery',
            output='screen'
        ),
        Node(
            package=controller_package,
            executable='ir',
            name='ir',
            output='screen'
        ),

        # 3. ROBOT STATE PUBLISHER (Corpo do robo)
        # Publica as transformações estáticas e dinâmicas baseadas no URDF e joint_states
        Node(
            package='robot_state_publisher',
            executable='robot_state_publisher',
            name='robot_state_publisher',
            output='screen',
            parameters=[{'robot_description': robot_desc}]
        ),

        # 4. DRIVER DO LIDAR
        # Chama o launch file oficial do pacote do Lidar
        IncludeLaunchDescription(
            PythonLaunchDescriptionSource(
                os.path.join(lidar_pkg_dir, 'launch', 'ydlidar_launch.py')
            )
        )
    ])
