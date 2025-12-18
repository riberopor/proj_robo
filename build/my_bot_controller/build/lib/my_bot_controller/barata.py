import rclpy
from rclpy.node import Node
from geometry_msgs.msg import Twist
from sensor_msgs.msg import LaserScan
from std_msgs.msg import Bool
from rclpy.qos import qos_profile_sensor_data  # <--- ESSENCIAL PARA O LIDAR FUNCIONAR
import random
import time

class BarataTonta(Node):
    def __init__(self):
        super().__init__('barata_tonta')

        # --- CONFIGURAÇÕES ---
        self.velocidade_frente = 0.02  # Aumentei um pouco (0.08 pode ser fraco demais para mover o motor)
        self.velocidade_re = -0.02
        self.velocidade_giro = 0.50
        self.distancia_parede = 0.15  # 40cm de distância para parar

        # Estados: 0=Andar, 1=Ré, 2=Girar
        self.estado = 0
        self.tempo_mudanca_estado = time.time()
        self.duracao_giro = 0.0
        self.direcao_giro = 1

        # Variáveis de Sensores
        self.tem_obstaculo_ir = False  # IR (Queda ou Colisão)
        self.distancia_frente = 9.9    # Lidar

        # --- SUBSCRIBERS ---
        
        # 1. IR (Infravermelho)
        # Certifique-se que seu nó 'ir' publica True/False neste tópico
        self.create_subscription(Bool, 'ir/blocked', self.ir_callback, 10)

        # 2. LIDAR (Laser)
        # O qos_profile_sensor_data permite ler dados "Best Effort" (padrão do YDLidar)
        self.create_subscription(LaserScan, '/scan', self.scan_callback, qos_profile_sensor_data)

        # --- PUBLISHER ---
        self.cmd_vel_pub = self.create_publisher(Twist, '/cmd_vel', 10)

        # Loop de Controle (10Hz - 10 vezes por segundo)
        self.timer = self.create_timer(0.1, self.control_loop)
        
        self.get_logger().info("Barata Tonta V3 Iniciada - QoS Corrigido!")

    def ir_callback(self, msg):
        # Assume que True = Bloqueado/Buraco
        self.tem_obstaculo_ir = msg.data
        if self.tem_obstaculo_ir:
            self.get_logger().warn("IR DETECTOU OBSTÁCULO!")

    def scan_callback(self, msg):
        # Pega um cone frontal (30 graus no total)
        # Ranges[0] geralmente é a frente
        
        # Cria uma lista apenas com valores válidos (ignora 0.0 e infinito)
        leituras_validas = []
        
        # Junta os ultimos 15 graus e os primeiros 15 graus
        cone = msg.ranges[-15:] + msg.ranges[0:15]

        for r in cone:
            # Filtra ruídos e infinitos
            if 0.05 < r < 10.0: 
                leituras_validas.append(r)

        if len(leituras_validas) > 0:
            self.distancia_frente = min(leituras_validas)
        else:
            # Se não tem leitura válida, assume que está livre
            self.distancia_frente = 9.9

    def control_loop(self):
        msg = Twist()
        agora = time.time()

        # --- LOGICA DA BARATA ---

        # Prioridade 1: Segurança (IR detectou algo muito perto ou buraco)
        if self.tem_obstaculo_ir and self.estado == 0:
            self.get_logger().info("PERIGO IR -> Dando Ré")
            self.estado = 1 # Vai para Ré
            self.tempo_mudanca_estado = agora

        # Prioridade 2: Lidar detectou parede
        elif self.distancia_frente < self.distancia_parede and self.estado == 0:
            self.get_logger().info(f"PAREDE A {self.distancia_frente:.2f}m -> Dando Ré")
            self.estado = 1 # Vai para Ré
            self.tempo_mudanca_estado = agora

        # --- MÁQUINA DE ESTADOS ---

        if self.estado == 0: # ANDAR PARA FRENTE
            msg.linear.x = self.velocidade_frente
            msg.angular.z = 0.0

        elif self.estado == 1: # RÉ (Dura 1.5 segundos)
            msg.linear.x = self.velocidade_re
            msg.angular.z = 0.0
            
            if (agora - self.tempo_mudanca_estado) > 1.5:
                # Terminou a ré, agora vamos girar
                self.estado = 2
                self.tempo_mudanca_estado = agora
                # Escolhe lado aleatório e tempo aleatório
                self.direcao_giro = random.choice([-1, 1])
                self.duracao_giro = random.uniform(1.0, 3.0) 
                self.get_logger().info("GIRANDO...")

        elif self.estado == 2: # GIRAR
            msg.linear.x = 0.0
            msg.angular.z = self.velocidade_giro * self.direcao_giro

            if (agora - self.tempo_mudanca_estado) > self.duracao_giro:
                # Terminou o giro, volta a andar
                self.estado = 0
                self.get_logger().info("VOLTANDO A ANDAR")

        # Publica a velocidade calculada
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
        node.cmd_vel_pub.publish(Twist())
        node.destroy_node()
        rclpy.shutdown()

if __name__ == '__main__':
    main()
