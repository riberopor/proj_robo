import rclpy
from rclpy.node import Node
from std_msgs.msg import Bool
import RPi.GPIO as GPIO


class IRNode(Node):
    def __init__(self):
        super().__init__('ir')

        # Parâmetros
        self.declare_parameter('pin_left', 16)      # IR esquerda (BCM)
        self.declare_parameter('pin_right', 25)     # IR direita (BCM)
        self.declare_parameter('active_low', True)  # LOW = bloqueado
        self.declare_parameter('pull', 'up')        # 'up' | 'down' | 'none'
        self.declare_parameter('stop_on_block', True)
        self.declare_parameter('rate_hz', 20.0)

        self.pin_left = int(self.get_parameter('pin_left').value)
        self.pin_right = int(self.get_parameter('pin_right').value)
        self.active_low = bool(self.get_parameter('active_low').value)
        self.pull = str(self.get_parameter('pull').value).lower()
        self.stop_on_block = bool(self.get_parameter('stop_on_block').value)
        self.rate_hz = float(self.get_parameter('rate_hz').value)

        GPIO.setwarnings(False)
        GPIO.setmode(GPIO.BCM)

        if self.pull == 'up':
            pud = GPIO.PUD_UP
        elif self.pull == 'down':
            pud = GPIO.PUD_DOWN
        else:
            pud = GPIO.PUD_OFF

        GPIO.setup(self.pin_left, GPIO.IN, pull_up_down=pud)
        GPIO.setup(self.pin_right, GPIO.IN, pull_up_down=pud)

        # Publishers
        self.pub_left = self.create_publisher(Bool, 'ir/blocked_left', 10)
        self.pub_right = self.create_publisher(Bool, 'ir/blocked_right', 10)
        self.pub_blocked = self.create_publisher(Bool, 'ir/blocked', 10)
        self.pub_estop = self.create_publisher(Bool, 'emergency_stop', 10)

        # Estados
        self.blocked_left = False
        self.blocked_right = False
        self.blocked_any = False
        self._last_estop = None  # para publicar 1x no início e depois só quando mudar

        period = 1.0 / max(self.rate_hz, 1.0)
        self.timer = self.create_timer(period, self.loop)

        self.get_logger().info(
            f"ir pronto | left={self.pin_left} right={self.pin_right} pull={self.pull} "
            f"active_low={self.active_low} stop_on_block={self.stop_on_block}"
        )

    def _read_blocked_pin(self, pin: int) -> bool:
        v = GPIO.input(pin)
        return (v == GPIO.LOW) if self.active_low else (v == GPIO.HIGH)

    def loop(self):
        new_left = self._read_blocked_pin(self.pin_left)
        new_right = self._read_blocked_pin(self.pin_right)
        new_any = bool(new_left or new_right)

        if new_any != self.blocked_any:
            if new_any:
                self.get_logger().warn("IR BLOQUEADO (L ou R) -> STOP")
            else:
                self.get_logger().info("IR liberado")

        self.blocked_left = new_left
        self.blocked_right = new_right
        self.blocked_any = new_any

        msg = Bool()

        msg.data = self.blocked_left
        self.pub_left.publish(msg)

        msg.data = self.blocked_right
        self.pub_right.publish(msg)

        msg.data = self.blocked_any
        self.pub_blocked.publish(msg)

        estop = bool(self.stop_on_block and self.blocked_any)

        # Publica /emergency_stop só quando muda (não “martela false”)
        if self._last_estop is None or estop != self._last_estop:
            msg_estop = Bool()
            msg_estop.data = estop
            self.pub_estop.publish(msg_estop)
            self._last_estop = estop

    def destroy_node(self):
        try:
            GPIO.cleanup()
        except Exception:
            pass
        super().destroy_node()


def main(args=None):
    rclpy.init(args=args)
    node = IRNode()
    try:
        rclpy.spin(node)
    except KeyboardInterrupt:
        pass
    finally:
        node.destroy_node()
        rclpy.shutdown()
