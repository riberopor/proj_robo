#!/usr/bin/env python3
"""
battery_node.py (ADS1115 - somente A0)

Publica sensor_msgs/BatteryState em /battery_state lendo a tensão do pino A0 do ADS1115.

- O ADS1115 tem entradas A0..A3.
- Este nó SEMPRE lê A0 (canal 0). Não usa P0/P1/P2/P3.
- Se o YAML tiver ads_channel, será ignorado (para não quebrar seu params file).
"""

import rclpy
from rclpy.node import Node
from sensor_msgs.msg import BatteryState


class BatteryNode(Node):
    def __init__(self):
        super().__init__('battery')

        # ---------- Parâmetros ----------
        self.declare_parameters(
            namespace='',
            parameters=[
                ('publish_rate_hz', 1.0),
                ('frame_id', ''),

                # Divisor resistivo: Vbat -> Vadc
                ('r1_ohms', 40000.0),
                ('r2_ohms', 10000.0),

                # % simples (linear) por tensão
                ('v_bat_full', 16.8),
                ('v_bat_empty', 8.0),

                # ADS1115
                ('i2c_bus', 1),
                ('ads_address', 0x48),
                ('ads_gain', 1.0),  # 2/3, 1, 2, 4, 8, 16

                # Compatibilidade: se existir no YAML, não quebra (mas será ignorado)
                ('ads_channel', 0),

                # Debug
                ('log_debug', False),
            ]
        )

        self.publish_rate_hz = float(self.get_parameter('publish_rate_hz').value)
        self.frame_id = str(self.get_parameter('frame_id').value)

        self.r1 = float(self.get_parameter('r1_ohms').value)
        self.r2 = float(self.get_parameter('r2_ohms').value)
        if self.r1 <= 0.0 or self.r2 <= 0.0:
            raise ValueError("r1_ohms e r2_ohms devem ser > 0")

        self.vbat_factor = (self.r1 + self.r2) / self.r2

        self.v_full = float(self.get_parameter('v_bat_full').value)
        self.v_empty = float(self.get_parameter('v_bat_empty').value)
        if self.v_full <= self.v_empty:
            raise ValueError("v_bat_full deve ser maior que v_bat_empty")

        self.i2c_bus = int(self.get_parameter('i2c_bus').value)
        self.ads_address = int(self.get_parameter('ads_address').value)
        self.ads_gain = float(self.get_parameter('ads_gain').value)

        # SEMPRE A0
        requested = int(self.get_parameter('ads_channel').value)
        if requested != 0:
            self.get_logger().warn(f"ads_channel={requested} foi informado, mas este nó usa SOMENTE A0 (canal 0).")
        self.ads_channel = 0

        self.log_debug = bool(self.get_parameter('log_debug').value)

        # ---------- ADC (biblioteca clássica Adafruit-ADS1x15) ----------
        try:
            import Adafruit_ADS1x15
            self.adc = Adafruit_ADS1x15.ADS1115(address=self.ads_address, busnum=self.i2c_bus)
        except Exception as e:
            self.get_logger().error(f"Falha ao iniciar ADS1115 (Adafruit_ADS1x15): {e}")
            raise

        # ganho -> full-scale (V)
        self.fs_by_gain = {
            2/3: 6.144,
            1.0: 4.096,
            2.0: 2.048,
            4.0: 1.024,
            8.0: 0.512,
            16.0: 0.256,
        }
        self.ads_gain = self._normalize_gain(self.ads_gain)

        # ---------- ROS pub/timer ----------
        self.pub = self.create_publisher(BatteryState, 'battery_state', 10)

        period = 1.0 / max(self.publish_rate_hz, 1e-6)
        self.timer = self.create_timer(period, self.publish_once)

        self.get_logger().info(
            "battery pronto | "
            f"addr=0x{self.ads_address:02x} bus={self.i2c_bus} canal=A0 gain={self.ads_gain} | "
            f"R1={self.r1} R2={self.r2} fator={self.vbat_factor:.3f} | "
            f"full={self.v_full}V empty={self.v_empty}V"
        )

    # ---------- Helpers ----------
    def _normalize_gain(self, g: float) -> float:
        if g in self.fs_by_gain:
            return g
        candidates = list(self.fs_by_gain.keys())
        closest = min(candidates, key=lambda x: abs(x - g))
        self.get_logger().warn(f"ads_gain={g} não reconhecido. Usando o mais próximo: {closest}")
        return closest

    def _raw_to_signed_16(self, raw: int) -> int:
        raw &= 0xFFFF
        if raw & 0x8000:
            raw -= 0x10000
        return raw

    def _read_adc_raw_a0(self) -> int:
        raw = int(self.adc.read_adc(self.ads_channel, gain=self.ads_gain))  # canal 0 (A0)
        return self._raw_to_signed_16(raw)

    def _raw_to_vadc(self, raw_signed: int) -> float:
        fs = float(self.fs_by_gain[self.ads_gain])
        vadc = (raw_signed / 32768.0) * fs
        if vadc < 0.0:
            vadc = 0.0
        return vadc

    def _vadc_to_vbat(self, vadc: float) -> float:
        return vadc * self.vbat_factor

    def _percent_from_vbat(self, vbat: float) -> float:
        if vbat >= self.v_full:
            return 1.0
        if vbat <= self.v_empty:
            return 0.0
        return (vbat - self.v_empty) / (self.v_full - self.v_empty)

    # ---------- Publicação ----------
    def publish_once(self):
        raw = self._read_adc_raw_a0()
        vadc = self._raw_to_vadc(raw)
        vbat = self._vadc_to_vbat(vadc)
        pct = self._percent_from_vbat(vbat)

        if self.log_debug:
            self.get_logger().info(
                f"[battery debug] A0 raw={raw}  Vadc={vadc:.4f}V  Vbat={vbat:.4f}V  pct={pct*100:.1f}%"
            )

        msg = BatteryState()
        msg.header.stamp = self.get_clock().now().to_msg()
        msg.header.frame_id = self.frame_id

        msg.voltage = float(vbat)
        msg.percentage = float(pct)
        msg.present = True

        msg.power_supply_status = BatteryState.POWER_SUPPLY_STATUS_DISCHARGING
        msg.power_supply_health = BatteryState.POWER_SUPPLY_HEALTH_GOOD
        msg.power_supply_technology = BatteryState.POWER_SUPPLY_TECHNOLOGY_LION

        self.pub.publish(msg)


def main(args=None):
    rclpy.init(args=args)
    node = BatteryNode()
    try:
        rclpy.spin(node)
    except KeyboardInterrupt:
        pass
    finally:
        node.destroy_node()
        rclpy.shutdown()


if __name__ == '__main__':
    main()
