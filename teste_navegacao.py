import time
from geometry_msgs.msg import PoseStamped
from nav2_simple_commander.robot_navigator import BasicNavigator, TaskResult
import rclpy

def main():
    # 1. Inicia o ROS 2
    rclpy.init()
    
    # 2. Cria o navegador (o "capitão" do navio)
    navigator = BasicNavigator()

    # 3. Define a posição inicial (Opcional se já definiu no Rviz)
    # Se o robô já sabe onde está (pelo AMCL), comente este bloco.
    # Aqui assumimos que ele liga na posição 0,0 do mapa.
    initial_pose = PoseStamped()
    initial_pose.header.frame_id = 'map'
    initial_pose.header.stamp = navigator.get_clock().now().to_msg()
    initial_pose.pose.position.x = 0.0
    initial_pose.pose.position.y = 0.0
    initial_pose.pose.orientation.z = 0.0
    initial_pose.pose.orientation.w = 1.0 # 1.0 = virado para frente
    
    print("Definindo Posição Inicial...")
    navigator.setInitialPose(initial_pose)

    # 4. Espera o Nav2 estar 100% pronto
    print("Aguardando o Nav2 ficar ativo...")
    navigator.waitUntilNav2Active()

    # 5. Define o OBJETIVO (Goal)
    goal_pose = PoseStamped()
    goal_pose.header.frame_id = 'map'
    goal_pose.header.stamp = navigator.get_clock().now().to_msg()
    
    # --- MUDAR AQUI: Para onde ele vai? ---
    goal_pose.pose.position.x = 1.5  # Vai para X = 1.5 metros
    goal_pose.pose.position.y = 0.0
    goal_pose.pose.orientation.w = 1.0 # Mantém a orientação
    # --------------------------------------

    print(f"Indo para: {goal_pose.pose.position.x}, {goal_pose.pose.position.y}")
    navigator.goToPose(goal_pose)

    # 6. Loop de Feedback (enquanto ele anda)
    while not navigator.isTaskComplete():
        feedback = navigator.getFeedback()
        # Imprime quanto falta para chegar (aproximadamente)
        # print(f"Distância restante: {feedback.distance_remaining:.2f}m")
        # (Descomente a linha acima se quiser ver o log spamando)
        pass

    # 7. Resultado Final
    result = navigator.getResult()
    
    if result == TaskResult.SUCCEEDED:
        print("✅ Chegamos ao destino com sucesso!")
    elif result == TaskResult.CANCELED:
        print("⚠️ A tarefa foi cancelada.")
    elif result == TaskResult.FAILED:
        print("❌ Falha na navegação!")

    navigator.lifecycleShutdown()
    exit(0)

if __name__ == '__main__':
    main()
