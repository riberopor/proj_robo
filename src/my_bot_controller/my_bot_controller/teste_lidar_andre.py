import rclpy
from rclpy.node import Node
from sensor_msgs.msg import LaserScan
from rclpy.qos import QoSProfile, ReliabilityPolicy

class LidarTester(Node):
    def __init__(self):
        super().__init__('lidar_tester')
        
        # Configuração de QoS para garantir que o LiDAR conecte
        qos_policy = QoSProfile(depth=10, reliability=ReliabilityPolicy.BEST_EFFORT)

        self.create_subscription(LaserScan, '/scan', self.scan_callback, qos_policy)
        self.get_logger().info("--- TESTANDO LIDAR ---")
        self.get_logger().info("Coloque a mão na FRENTE do robô agora!")

    def scan_callback(self, msg):
        total_leituras = len(msg.ranges)
        meio = int(total_leituras / 2)
        quarto = int(total_leituras / 4)
        tres_quartos = int(3 * total_leituras / 4)

        # Pega leituras chave
        frente_index_0 = msg.ranges[0]
        tras_ou_frente_meio = msg.ranges[meio]
        
        # Formata para evitar 'inf' quebrando o print
        def fmt(val):
            return f"{val:.2f}" if isinstance(val, float) and val < 100 else str(val)

        print(f"Index 0: {fmt(frente_index_0)} | Index {meio}: {fmt(tras_ou_frente_meio)} | Total Pontos: {total_leituras}")

def main(args=None):
    rclpy.init(args=args)
    node = LidarTester()
    try:
        rclpy.spin(node)
    except KeyboardInterrupt:
        pass
    finally:
        node.destroy_node()
        rclpy.shutdown()

if __name__ == '__main__':
    main()
