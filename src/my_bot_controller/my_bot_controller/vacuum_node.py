#!/usr/bin/env python3
import rclpy
from rclpy.node import Node
from std_srvs.srv import SetBool
import RPi.GPIO as GPIO


class VacuumNode(Node):
    def __init__(self):
        super().__init__('vacuum')

        self.declare_parameters(
            namespace='',
            parameters=[
                ('gpio.vacuum_pin', 24),     # BCM
                ('gpio.active_high', True),  # True: HIGH liga / False: LOW liga
                ('autostart', False),
            ]
        )

        self.vacuum_pin = int(self.get_parameter('gpio.vacuum_pin').value)
        self.active_high = bool(self.get_parameter('gpio.active_high').value)
        self.autostart = bool(self.get_parameter('autostart').value)

        GPIO.setwarnings(False)
        GPIO.setmode(GPIO.BCM)
        GPIO.setup(self.vacuum_pin, GPIO.OUT)

        self.enabled = False
        self._apply_output(False)

        self.srv = self.create_service(SetBool, 'vacuum/enable', self.on_enable)

        if self.autostart:
            self._apply_output(True)

        self.get_logger().info(
            f"vacuum pronto | pin={self.vacuum_pin} | active_high={self.active_high} | autostart={self.autostart}"
        )

    def _apply_output(self, enable: bool):
        self.enabled = bool(enable)
        if self.active_high:
            GPIO.output(self.vacuum_pin, GPIO.HIGH if self.enabled else GPIO.LOW)
        else:
            GPIO.output(self.vacuum_pin, GPIO.LOW if self.enabled else GPIO.HIGH)

    def on_enable(self, request: SetBool.Request, response: SetBool.Response):
        self._apply_output(request.data)
        response.success = True
        response.message = "vacuum ON" if self.enabled else "vacuum OFF"
        self.get_logger().info(response.message)
        return response

    def destroy_node(self):
        try:
            self._apply_output(False)
        except Exception:
            pass
        try:
            GPIO.cleanup(self.vacuum_pin)
        except Exception:
            pass
        super().destroy_node()


def main(args=None):
    rclpy.init(args=args)
    node = VacuumNode()
    try:
        rclpy.spin(node)
    except KeyboardInterrupt:
        pass
    finally:
        node.destroy_node()
        rclpy.shutdown()


if __name__ == '__main__':
    main()
