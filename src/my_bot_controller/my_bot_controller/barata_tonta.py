import rclpy
from rclpy.node import Node
from geometry_msgs.msg import Twist
from sensor_msgs.msg import LaserScan
from std_msgs.msg import Bool
import random
import time

class BarataTonta(Node):
    def __init__(self):
        super().__init__('barata_tonta')

        # --- PARÂMETROS ---
        self.velocidade_frente = 0.2    # m/s
        self.velocidade_re = -0.15      # m/s (para fugir do buraco)
        self.velocidade_giro = 1.0      # rad/s
        self.distancia_parede = 0.40    # Metros (Distância para começar a desviar)
        
        # --- ESTADOS ---
        # 0: Andando
        # 1: Desviando de Parede
        # 2: Fugindo de Buraco (Prioridade Máxima)
        self.estado = 0
        self.tempo_inicio_estado = time.time()
        self.direcao_giro = 1 # 1 esquerda, -1 direita

        # --- SUBSCRIBERS ---
        # Ouve o sensor de queda (seu ir_node.py)
        self.create_subscription(Bool, 'ir/blocked', self.ir_callback, 10)
        
        # Ouve o LiDAR
        self.create_subscription(LaserScan, '/scan', self.scan_callback, 10)

        # --- PUBLISHER ---
        # Manda comando para as rodas
        self.cmd_vel_pub = self.create_publisher(Twist, '/cmd_vel', 10)

        # Variáveis de controle
        self.tem_buraco = False
        self.tem_parede = False
        self.distancia_frente = 9.9 # Valor inicial alto

        # Loop de controle (10Hz)
        self.timer = self.create_timer(0.1, self.control_loop)

        self.get_logger().info("Barata Tonta Iniciada! Cuidado com os pés...")

    def ir_callback(self, msg):
        # Se msg.data for True, tem sensor bloqueado (chão sumiu ou obstáculo IR)
        # O ir_node manda True quando detecta o problema
        self.tem_buraco = msg.data

    def scan_callback(self, msg):
        # O LiDAR manda um array de distâncias (ranges).
        # Precisamos ver apenas o que está na FRENTE do robô.
        # Geralmente frente é o índice 0 (ou o meio do array, depende do LiDAR).
        # Vamos pegar um cone de +/- 20 graus na frente.
        
        # Lidar 360 graus típico: index 0 é frente, index 180 é trás.
        # Vamos pegar uma média dos raios centrais para evitar ruído.
        
        try:
            # Pega 10 leituras de cada lado do centro (índice 0)
            # Nota: Ranges[0] as vezes é 'inf'. Precisamos filtrar.
            
            # Pega do final da lista (350 a 360 graus) e do inicio (0 a 10 graus)
            frente_esq = msg.ranges[0:15]
            frente_dir = msg.ranges[-15:]
            
            cone_frente = frente_esq + frente_dir
            
            # Filtra infinitos e zeros (erros)
            validos = [x for x in cone_frente if 0.05 < x < 10.0]
            
            if len(validos) > 0:
                self.distancia_frente = min(validos)
            else:
                self.distancia_frente = 9.9 # Caminho livre se sensor falhar
                
        except:
            pass

    def control_loop(self):
        msg = Twist()
        agora = time.time()

        # --- LÓGICA DE PRIORIDADES ---

        # 1. PRIORIDADE MÁXIMA: BURACO (IR)
        if self.tem_buraco:
            if self.estado != 2:
                self.get_logger().warn("OPA! BURACO! Dando ré!")
                self.estado = 2
                self.tempo_inicio_estado = agora
            
            # Ação: Ré
            msg.linear.x = self.velocidade_re
            msg.angular.z = 0.0

        # Lógica de sair do estado de buraco (Recuar por 1 segundo)
        elif self.estado == 2:
            if agora - self.tempo_inicio_estado < 1.0:
                # Continua dando ré por 1s mesmo que sensor limpe
                msg.linear.x = self.velocidade_re
            else:
                # Depois da ré, gira para mudar de direção
                self.estado = 1 
                self.direcao_giro = random.choice([-1, 1]) # Gira aleatório
                self.tempo_inicio_estado = agora

        # 2. PRIORIDADE MÉDIA: PAREDE (LiDAR)
        elif self.distancia_frente < self.distancia_parede:
            if self.estado != 1:
                self.get_logger().info(f"Parede a {self.distancia_frente:.2f}m. Girando...")
                self.estado = 1
                self.tempo_inicio_estado = agora
                # Escolhe lado aleatório para girar na primeira detecção
                self.direcao_giro = random.choice([-1, 1])

            # Ação: Girar no próprio eixo
            msg.linear.x = 0.0
            msg.angular.z = self.velocidade_giro * self.direcao_giro

        # Lógica de sair do giro (Girar por pelo menos 0.5s ou até limpar)
        elif self.estado == 1:
            # Se já girou um pouco E o caminho está livre
            if (agora - self.tempo_inicio_estado > 0.5) and (self.distancia_frente > (self.distancia_parede + 0.1)):
                self.estado = 0 # Volta a andar
                self.get_logger().info("Caminho livre! Avante!")
            else:
                # Continua girando
                msg.linear.x = 0.0
                msg.angular.z = self.velocidade_giro * self.direcao_giro

        # 3. PRIORIDADE BAIXA: ANDAR (Wander)
        else:
            self.estado = 0
            msg.linear.x = self.velocidade_frente
            msg.angular.z = 0.0

        # Publica
        self.cmd_vel_pub.publish(msg)

def main(args=None):
    rclpy.init(args=args)
    node = BarataTonta()
    try:
        rclpy.spin(node)
    except KeyboardInterrupt:
        pass
    finally:
        # Para o robô ao encerrar
        shutdown_msg = Twist()
        node.cmd_vel_pub.publish(shutdown_msg)
        node.destroy_node()
        rclpy.shutdown()

if __name__ == '__main__':
    main()
