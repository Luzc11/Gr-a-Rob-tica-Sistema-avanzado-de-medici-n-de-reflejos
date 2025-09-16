
from machine import Pin, PWM, ADC
import time

# Servo de la base (rotación) en GPIO 18
servo_base = PWM(Pin(18), freq=50)
# Servo del brazo (elevación) en GPIO 19
servo_brazo = PWM(Pin(19), freq=50)

# Potenciómetro 1: GPIO 32, 12 bits (0..4095). ATTN_11DB = mide hasta ~3.3 V
pot1 = ADC(Pin(32))
pot1.atten(ADC.ATTN_11DB)
pot1.width(ADC.WIDTH_12BIT)

# Potenciómetro 2: GPIO 33, 10 bits (0..1023). ATTN_11DB = mide hasta ~3.3 V
pot2 = ADC(Pin(33))
pot2.atten(ADC.ATTN_11DB)
pot2.width(ADC.WIDTH_10BIT)

# LEDs y Buzzer
led_verde = Pin(16, Pin.OUT)  # ON en modo manual
led_rojo  = Pin(17, Pin.OUT)  # ON en modo automático
buzzer    = Pin(21, Pin.OUT)  # Suena en automáticos (buzzer activo)

#Pulsadores (entradas con PULL-UP interno) ---
btn_ret = Pin(25, Pin.IN, Pin.PULL_UP)  # Pulsador 1: retorno inicial
btn_rut = Pin(26, Pin.IN, Pin.PULL_UP)  # Pulsador 2: rutina predefinida

#ESTADO INICIAL
# Rango típico de "duty" para servos
DUTY_MIN, DUTY_MAX = 26, 123

# Posiciones actuales (centrados)
db = dr = (DUTY_MIN + DUTY_MAX) // 2
servo_base.duty(db)
servo_brazo.duty(dr)

# DEADBand: NO mover si el cambio al objetivo es menor a este valor de duty
DEADBAND = 2

# 3) FUNCIONES AUXILIARES

def map_value(x, a, b, c, d):
    """
    Convierte un valor del rango [a..b] a [c..d].
    Ejemplo: 0..4095 (ADC) --> 26..123 (duty servo)
    """
    return int((x - a) * (d - c) / (b - a) + c)
def mover_suave(servo, start, end, paso=2, t=0.02):
    """
    Mueve el servo desde 'start' hasta 'end' en pequeños pasos.
    - 'paso' define qué tan grande es cada avance (más pequeño = más suave).
    - 't' es la pausa entre pasos (más grande = más lento).
    Devuelve el 'end' alcanzado (nuevo duty actual).
    """
    if start < end:
        for d in range(start, end, paso):
            servo.duty(d)
            time.sleep(t)
    else:
        for d in range(start, end, -paso):
            servo.duty(d)
            time.sleep(t)
    servo.duty(end)   # asegurar el duty final exacto
    return end

# MENSAJE DE INICIO (MODO MANUAL)
print("Sistema listo en MODO MANUAL (potenciómetros)")
led_verde.value(1)   # LED verde encendido = manual
led_rojo.value(0)    # LED rojo y buzzer apagados
buzzer.value(0)

#  BUCLE PRINCIPAL
#    - Lee pulsadores: si se presionan, corre automáticos.
#    - Si no, se queda en manual (potenciómetros -> servos).
# ---------------------------------------------------------
while True:
    # A) AUTOMÁTICO: RETORNO INICIAL
    # Los botones están con PULL-UP: value() == 0 significa "presionado".
    if btn_ret.value() == 0:
        # Modo automático: LED rojo ON, buzzer ON, verde OFF
        led_verde.value(0)
        led_rojo.value(1)
        buzzer.value(1)

        # Mover ambos servos a posición inicial (DUTY_MIN) suavemente
        db = mover_suave(servo_base, db, DUTY_MIN)
        dr = mover_suave(servo_brazo, dr, DUTY_MIN)

        # Volver a modo manual: rojo OFF, buzzer OFF, verde ON
        led_rojo.value(0)
        buzzer.value(0)
        led_verde.value(1)

        # Antirrebote sencillo: pequeña espera para no reactivar de inmediato
        time.sleep(0.2)

#    AUTOMÁTICO: RUTINA PREDEFINIDA

    elif btn_rut.value() == 0:
        # Modo automático: LED rojo ON, buzzer ON, verde OFF
        led_verde.value(0)
        led_rojo.value(1)
        buzzer.value(1)

        # Secuencia de ejemplo (ajústala si tu mecánica lo pide)
        db = mover_suave(servo_base, db, 100)     # base ~90°
        dr = mover_suave(servo_brazo, dr, 80)     # brazo baja
        db = mover_suave(servo_base, db, 50)      # base al centro
        dr = mover_suave(servo_brazo, dr, DUTY_MIN)  # brazo vuelve arriba
        db = mover_suave(servo_base, db, DUTY_MIN)   # base vuelve al inicio

        # Volver a modo manual: rojo OFF, buzzer OFF, verde ON
        led_rojo.value(0)
        buzzer.value(0)
        led_verde.value(1)

        # Antirrebote sencillo
        time.sleep(0.2)
        
    # MODO MANUAL (por defecto)
    else:
        # Leer potenciómetros (sin promedio para mantener el código simple)
        val1 = pot1.read() # - pot1:  0..4095  (12 bits)
        val2 = pot2.read()# - pot2:  0..1023  (10 bits)

        # Convertir lectura de ADC al rango de duty del servo
        target_db = map_value(val1, 0, 4095, DUTY_MIN, DUTY_MAX)
        target_dr = map_value(val2, 0, 1023, DUTY_MIN, DUTY_MAX)

        # DEADBand: mover solo si la diferencia es "grande"
        # Evita que el servo vibre por cambios de 1 o 2 unidades del ADC.
        if abs(target_db - db) > DEADBAND:
            db = target_db
            servo_base.duty(db)

        if abs(target_dr - dr) > DEADBAND:
            dr = target_dr
            servo_brazo.duty(dr)
            
        # Señalización de estado (manual)
        led_verde.value(1)
        led_rojo.value(0)
        buzzer.value(0)
        
    # Pequeña pausa para que el bucle no corra a demasiados Hz
    time.sleep(0.02)  # ~50 Hz
