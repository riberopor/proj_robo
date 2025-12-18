#!/usr/bin/env python3
import rclpy
from rclpy.node import Node
from rclpy.action import ActionClient
from geometry_msgs.msg import PoseStamped, Point32, Polygon
from opennav_coverage_msgs.action import NavigateCompleteCoverage

class CoverageClient(Node):
    def __init__(self):
        super().__init__('coverage_client_headless')
        self._action_client = ActionClient(self, NavigateCompleteCoverage, 'navigate_complete_coverage')

    def send_goal(self):
        print("Aguardando servidor de cobertura...")
        self._action_client.wait_for_server()

        goal_msg = NavigateCompleteCoverage.Goal()
        
        # --- CONFIGURAÇÃO DA ÁREA DE LIMPEZA ---
        # Defina um polígono (quadrado de 2x2m a frente do robô como exemplo)
        # Em um cenário real, você pode passar coordenadas fixas do mapa da sua sala.
        
        poly = Polygon()
        p1, p2, p3, p4 = Point32(), Point32(), Point32(), Point32()
        
        # Coordenadas relativas ao frame 'map' (Certifique-se que o SLAM está rodando)
        # Exemplo: Limpar uma área que começa no X=0.5 até X=2.5
        p1.x, p1.y = 0.5, 0.5
        p2.x, p2.y = 2.5, 0.5
        p3.x, p3.y = 2.5, 2.5
        p4.x, p4.y = 0.5, 2.5
        
        poly.points = [p1, p2, p3, p4]
        
        goal_msg.max_overlap_areas = [poly]
        
        # Configuração da Behavior Tree
        goal_msg.behavior_tree = "/home/andre/robo_aspirador_ws/src/my_bot_bringup/config/coverage_bt.xml"
        
        print("Enviando comando de cobertura...")
        self._send_goal_future = self._action_client.send_goal_async(goal_msg)
        self._send_goal_future.add_done_callback(self.goal_response_callback)

    def goal_response_callback(self, future):
        goal_handle = future.result()
        if not goal_handle.accepted:
            print('O robô recusou o pedido :(')
            return

        print('Pedido aceito! O robô vai começar a limpar.')
        self._get_result_future = goal_handle.get_result_async()
        self._get_result_future.add_done_callback(self.get_result_callback)

    def get_result_callback(self, future):
        print('Limpeza finalizada!')
        rclpy.shutdown()

def main(args=None):
    rclpy.init(args=args)
    action_client = CoverageClient()
    action_client.send_goal()
    rclpy.spin(action_client)

if __name__ == '__main__':
    main()
