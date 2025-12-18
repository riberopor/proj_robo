import rclpy
from rclpy.node import Node
from geometry_msgs.msg import Twist, TransformStamped, Quaternion
from nav_msgs.msg import Odometry
from tf2_ros import TransformBroadcaster
import RPi.GPIO as GPIO
import time
import math
import threading

# --- CONFIGURACOES DE FORCA ---
# Se o teclado mandar 1, o motor recebe 7. Isso vence o atrito.
MULTIPLICADOR_GIRO = 7.0   
MULTIPLICADOR_LINEAR = 1.5 
PWM_MINIMO = 50            
FREQ_PWM = 50

# --- PINAGEM ---
PINO_ENCODER_ESQ = 26
PINO_ENCODER_DIR = 6
IN3 = 17
IN4 = 27
IN1 = 22
IN2 = 23
ENA = 13
ENB = 12

class Encoder:
    def __init__(self, pino):
        self.pino = pino
        self.contador = 0
        self.direcao = 1 
        GPIO.setup(pino, GPIO.IN, pull_up_down=GPIO.PUD_UP)
        self.estado_ant = GPIO.input(pino)

    def atualizar(self):
        leitura = GPIO.input(self.pino)
        if leitura != self.estado_ant:
            if leitura == 1:
                self.contador += self.direcao 
            self.estado_ant = leitura

class MotorDriver(Node):
    def __init__(self):
        super().__init__('motor_driver')
        GPIO.setmode(GPIO.BCM)
        GPIO.setwarnings(False)
        self.setup_motores()
        
        self.enc_esq = Encoder(PINO_ENCODER_ESQ)
        self.enc_dir = Encoder(PINO_ENCODER_DIR)
        self.x = 0.0
        self.y = 0.0
        self.th = 0.0 
        self.last_time = self.get_clock().now()
        self.prev_ticks_esq = 0
        self.prev_ticks_dir = 0
        
        self.sub = self.create_subscription(Twist, 'cmd_vel', self.cmd_vel_callback, 10)
        self.odom_pub = self.create_publisher(Odometry, 'odom', 10)
        self.tf_broadcaster = TransformBroadcaster(self)
        self.timer = self.create_timer(0.1, self.update_odometry)
        
        self.running = True
        self.encoder_thread = threading.Thread(target=self.loop_leitura_encoders)
        self.encoder_thread.daemon = True
        self.encoder_thread.start()

        self.get_logger().info("=========================================")
        self.get_logger().info(f" DRIVER CORRETO ATIVO! Gain: {MULTIPLICADOR_GIRO}x")
        self.get_logger().info("=========================================")

    def setup_motores(self):
        for p in [IN1, IN2, IN3, IN4, ENA, ENB]:
            GPIO.setup(p, GPIO.OUT)
        self.pwm_a = GPIO.PWM(ENA, FREQ_PWM)
        self.pwm_b = GPIO.PWM(ENB, FREQ_PWM)
        self.pwm_a.start(0)
        self.pwm_b.start(0)

    def loop_leitura_encoders(self):
        while self.running:
            self.enc_esq.atualizar()
            self.enc_dir.atualizar()
            time.sleep(0.0001) 

    def update_odometry(self):
        current_time = self.get_clock().now()
        dt = (current_time - self.last_time).nanoseconds / 1e9
        self.last_time = current_time
        
        curr_ticks_esq = self.enc_esq.contador
        curr_ticks_dir = self.enc_dir.contador
        d_ticks_esq = curr_ticks_esq - self.prev_ticks_esq
        d_ticks_dir = curr_ticks_dir - self.prev_ticks_dir
        self.prev_ticks_esq = curr_ticks_esq
        self.prev_ticks_dir = curr_ticks_dir
        
        metros_por_tick = (math.pi * 0.065) / 20.0
        d_esq = d_ticks_esq * metros_por_tick
        d_dir = d_ticks_dir * metros_por_tick
        d_center = (d_esq + d_dir) / 2.0
        d_theta = (d_dir - d_esq) / 0.10
        
        self.x += d_center * math.cos(self.th)
        self.y += d_center * math.sin(self.th)
        self.th += d_theta
        self.th = math.atan2(math.sin(self.th), math.cos(self.th))
        
        q = Quaternion()
        q.z = math.sin(self.th / 2.0)
        q.w = math.cos(self.th / 2.0)
        
        t = TransformStamped()
        t.header.stamp = self.get_clock().now().to_msg()
        t.header.frame_id = 'odom'
        t.child_frame_id = 'base_link'
        t.transform.translation.x = self.x
        t.transform.translation.y = self.y
        t.transform.rotation = q
        self.tf_broadcaster.sendTransform(t)
        
        odom = Odometry()
        odom.header.stamp = self.get_clock().now().to_msg()
        odom.header.frame_id = 'odom'
        odom.child_frame_id = 'base_link'
        odom.pose.pose.position.x = self.x
        odom.pose.pose.position.y = self.y
        odom.pose.pose.orientation = q
        self.odom_pub.publish(odom)

    def cmd_vel_callback(self, msg):
        raw_linear = msg.linear.x
        raw_angular = msg.angular.z
        
        # APLICANDO O MULTIPLICADOR PARA VENCER O PESO
        linear = raw_linear * MULTIPLICADOR_LINEAR
        angular = raw_angular * MULTIPLICADOR_GIRO
        
        vel_esq = linear - angular
        vel_dir = linear + angular
        
        if abs(raw_angular) > 0:
            self.get_logger().info(f"CMD: {raw_angular:.2f} -> MOTOR: {angular:.2f}")

        maior = max(abs(vel_esq), abs(vel_dir))
        if maior > 1.0:
            vel_esq /= maior
            vel_dir /= maior

        self.enc_esq.direcao = 1 if vel_esq >= 0 else -1
        self.enc_dir.direcao = 1 if vel_dir >= 0 else -1

        self.set_motor(self.pwm_a, IN1, IN2, vel_esq)
        self.set_motor(self.pwm_b, IN3, IN4, vel_dir)

    def set_motor(self, pwm, in_a, in_b, vel):
        val_abs = abs(vel * 100)
        
        if val_abs < 1:
            duty = 0
        else:
            duty = PWM_MINIMO + (val_abs * (100 - PWM_MINIMO) / 100)
            
        duty = min(duty, 100.0)
        
        if vel > 0:
            GPIO.output(in_a, GPIO.HIGH)
            GPIO.output(in_b, GPIO.LOW)
        elif vel < 0:
            GPIO.output(in_a, GPIO.LOW)
            GPIO.output(in_b, GPIO.HIGH)
        else:
            GPIO.output(in_a, GPIO.LOW)
            GPIO.output(in_b, GPIO.LOW)
            
        pwm.ChangeDutyCycle(duty)

    def destroy_node(self):
        self.running = False
        self.pwm_a.stop()
        self.pwm_b.stop()
        GPIO.cleanup()
        super().destroy_node()

def main(args=None):
    rclpy.init(args=args)
    node = MotorDriver()
    try:
        rclpy.spin(node)
    except KeyboardInterrupt:
        pass
    finally:
        node.destroy_node()
        rclpy.shutdown()

if __name__ == '__main__':
    main()
