import RPi.GPIO as GPIO
import time

# SEUS PINOS (Confirmados)
IN1 = 27
IN2 = 17
IN3 = 23
IN4 = 22
ENA = 13
ENB = 12

# Configuração
GPIO.setmode(GPIO.BCM)
GPIO.setwarnings(False)
GPIO.setup([IN1, IN2, IN3, IN4, ENA, ENB], GPIO.OUT)

# PWM na Força MÁXIMA (100%)
pwm_a = GPIO.PWM(ENA, 1000)
pwm_b = GPIO.PWM(ENB, 1000)
pwm_a.start(100) 
pwm_b.start(100)

print("--- INICIANDO TESTE DE GIRO BRUTO ---")
print("CUIDADO: O robô vai tentar girar com força total por 2 segundos.")
time.sleep(1)

# Lógica: Esquerda PARA TRÁS, Direita PARA FRENTE
# Se isso não fizer ele girar, nada de software fará.
GPIO.output(IN1, GPIO.LOW)
GPIO.output(IN2, GPIO.HIGH) # Esq = Trás

GPIO.output(IN3, GPIO.HIGH) # Dir = Frente
GPIO.output(IN4, GPIO.LOW)

time.sleep(2)

print("--- PARANDO ---")
# Freio
GPIO.output(IN1, GPIO.LOW)
GPIO.output(IN2, GPIO.LOW)
GPIO.output(IN3, GPIO.LOW)
GPIO.output(IN4, GPIO.LOW)
pwm_a.stop()
pwm_b.stop()
GPIO.cleanup()
