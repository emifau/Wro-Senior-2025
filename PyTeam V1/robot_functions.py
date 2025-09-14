#!/usr/bin/env pybricks-micropython

from math import pi
from pybricks.hubs import EV3Brick
from pybricks.ev3devices import Motor, ColorSensor, GyroSensor
from pybricks.parameters import Port, Direction, Stop, Button, Color
from pybricks.tools import wait, StopWatch

# ------------------ Constantes y puertos ------------------
WHEEL_DIAMETER_MM = 62.4
AXLE_TRACK_MM     = 184
DEG_PER_MM        = 360.0 / (pi * WHEEL_DIAMETER_MM)

MIN_DC = 32
MAX_DC = 95

KP_FORWARD = 8.0
KD_FORWARD = 0.10
KP_TURN    = 6.0
KD_TURN    = 0.08

DEFAULT_BLACK = 15
DEFAULT_WHITE = 60

# ----------------------------------
# Detección por reflectancia (configurable)
# Edita estos valores si quieres que cierto "color" se detecte
# por reflectancia roja (sensor.reflection()) en lugar de usar
# el modo de color (sensor.color()).
#
# Umbrales recomendados por el usuario: 6 arriba (S1) y 6 abajo (S2)
# para negro, y habilitar lo mismo para azul.
# ----------------------------------
# Si True, al pedir BLACK/AZUL en las funciones de detección por color,
# se usará reflectancia <= umbral en cada sensor.
DETECT_BLACK_BY_REFLECTION = True
DETECT_BLUE_BY_REFLECTION  = True

# Umbrales por sensor (0..100). L = S1 (arriba), R = S2 (abajo)
BLACK_REF_THRESHOLD = { 'L': 14, 'R': 14 }
BLUE_REF_THRESHOLD  = { 'L': 31, 'R': 31 }

def _clamp(v, lo, hi):
    return lo if v < lo else hi if v > hi else v

def _wrap180(a):
    return (a + 180) % 360 - 180

class Kirby:
    def __init__(self):
        self.ev3 = EV3Brick()
        # Try to create each device; if not connected, leave as None
        try:
            self.mL = Motor(Port.A, positive_direction=Direction.COUNTERCLOCKWISE)
        except Exception:
            self.mL = None
        try:
            self.mR = Motor(Port.D)
        except Exception:
            self.mR = None
        try:
            self.garra = Motor(Port.B)
        except Exception:
            self.garra = None
        try:
            self.grip  = Motor(Port.C)
        except Exception:
            self.grip = None
        for m in (self.mL, self.mR, self.garra, self.grip):
            try:
                if m is not None:
                    m.reset_angle(0)
            except Exception:
                pass

        try:
            self.sL = ColorSensor(Port.S1)
        except Exception:
            self.sL = None
        try:
            self.sR = ColorSensor(Port.S2)
        except Exception:
            self.sR = None
        try:
            self.gy = GyroSensor(Port.S3)
            try:
                self.gy.reset_angle(0)
            except Exception:
                pass
        except Exception:
            self.gy = None

        # Reflectancias por defecto
        self.line_black = DEFAULT_BLACK
        self.line_white = DEFAULT_WHITE
        self.line_mid   = (self.line_black + self.line_white) / 2
        self.line_black_L = DEFAULT_BLACK
        self.line_white_L = DEFAULT_WHITE
        self.line_mid_L   = (self.line_black_L + self.line_white_L) / 2

        # Simple heading filter
        try:
            self._heading_f = float(self.gy.angle()) if self.gy is not None else 0.0
        except Exception:
            self._heading_f = 0.0
        self._alpha     = 0.25

    # -------- utilidades --------
    def set_heading_filter(self, alpha):
        if alpha < 0: alpha = 0
        if alpha > 1: alpha = 1
        self._alpha = alpha

    def heading(self):
        try:
            raw = float(self.gy.angle())
        except Exception:
            raw = self._heading_f
        self._heading_f = self._alpha * self._heading_f + (1 - self._alpha) * raw
        return self._heading_f

    def deg_from_mm(self, mm):
        return int(abs(mm) * DEG_PER_MM)

    def avg_drive_deg(self):
        return (abs(self.mL.angle()) + abs(self.mR.angle())) / 2

    def brake(self, ms=10):
        self.mL.brake(); self.mR.brake(); wait(ms)

    # -------- calibración --------
    def zero_gyro(self, settle_ms=1200):
        self.ev3.speaker.beep(600, 100)
        wait(settle_ms)
        self.gy.reset_angle(0)
        for _ in range(25):
            _ = self.gy.angle(); wait(10)
        self._heading_f = float(self.gy.angle())
        self.ev3.speaker.beep(900, 100)

    # -------- movimiento recto --------
    def drive_mm(self, mm, max_power=70, target_angle=None, ratio=0.3, accel=True, decel=True,
                 kp=KP_FORWARD, kd=KD_FORWARD, min_dc=MIN_DC, err_deadband=0.8):
        self.mL.reset_angle(0); self.mR.reset_angle(0)
        if target_angle is None: target_angle = self.gy.angle()
        last_err = 0.0; clk = StopWatch()
        direction = 1 if mm >= 0 else -1
        target_deg = self.deg_from_mm(mm)
        accel_span = int(target_deg * ratio)
        while True:
            cur_ang = self.heading()
            cur_deg = self.avg_drive_deg()
            left = target_deg - cur_deg
            if left <= 0: break

            raw_err = _wrap180(target_angle - cur_ang)
            err = 0.0 if abs(raw_err) < err_deadband else raw_err
            dt = max(clk.time(),1)/1000
            der = (err - last_err)/dt
            last_err = err; clk.reset()
            corr = kp*err + kd*der

            if accel and cur_deg < accel_span:
                base = min_dc + (cur_deg / max(1, accel_span)) * (max_power - min_dc)
            elif decel and left < accel_span:
                base = min_dc + (left / max(1, accel_span)) * (max_power - min_dc)
            else:
                base = max_power

            base = _clamp(base, min_dc, max_power)
            l = _clamp(direction*base + corr, -MAX_DC, MAX_DC)
            r = _clamp(direction*base - corr, -MAX_DC, MAX_DC)
            self.mL.dc(l); self.mR.dc(r)
        self.brake(10)

    # -------- giros --------
    def turn_in_place(self, target_angle, power=60, one_wheel=None, timeout_ms=3000, settle_ms=140):
        kP, kD = KP_TURN, KD_TURN
        last_err = 0.0; clk=StopWatch(); settle=StopWatch(); exitT=StopWatch()
        while True:
            cur = float(self.gy.angle())  # lectura cruda para respuesta rápida
            err = _wrap180(target_angle - cur)
            dt = max(clk.time(),1)/1000
            der = (err - last_err)/dt
            last_err = err; clk.reset()
            corr = _clamp(kP*err + kD*der, -power, power)
            if abs(corr) < MIN_DC and abs(err) > 1: corr = MIN_DC if corr>0 else -MIN_DC

            if   one_wheel == "left":  self.mL.dc(corr); self.mR.dc(0)
            elif one_wheel == "right": self.mL.dc(0);    self.mR.dc(-corr)
            else:                      self.mL.dc(corr); self.mR.dc(-corr)

            if exitT.time() > timeout_ms: break
            if abs(err) < 0.8:
                if settle.time() > settle_ms: break
            else:
                settle.reset()
            wait(1)
        self.brake(5)

    # -------- seguidores de línea (PD simple) --------
    def follow_line_right_mm(self, mm, base=55, kp=1.0, kd=0.06, target=None, steer_sign=1.0):
        if target is None: target = self.line_mid
        self.mL.reset_angle(0); self.mR.reset_angle(0)
        last_e = 0.0; clk=StopWatch()
        goal = self.deg_from_mm(mm)
        while True:
            cur_deg = self.avg_drive_deg()
            if cur_deg >= goal: break
            ref = self.sR.reflection()
            e = (target - ref)
            dt = max(clk.time(),1)/1000
            de = (e - last_e)/dt
            last_e = e; clk.reset()
            corr = steer_sign * (kp*e + kd*de)
            l = _clamp(base + corr, -MAX_DC, MAX_DC)
            r = _clamp(base - corr, -MAX_DC, MAX_DC)
            self.mL.dc(l); self.mR.dc(r)
            wait(1)
        self.brake(10)

    def follow_line_left_mm(self, mm, base=55, kp=1.0, kd=0.06, target=None, steer_sign=1.0):
        if target is None: target = self.line_mid_L
        self.mL.reset_angle(0); self.mR.reset_angle(0)
        last_e = 0.0; clk=StopWatch()
        goal = self.deg_from_mm(mm)
        while True:
            cur_deg = self.avg_drive_deg()
            if cur_deg >= goal: break
            ref = self.sL.reflection()
            e = (target - ref)
            dt = max(clk.time(),1)/1000
            de = (e - last_e)/dt
            last_e = e; clk.reset()
            corr = steer_sign * (kp*e + kd*de)
            l = _clamp(base + corr, -MAX_DC, MAX_DC)
            r = _clamp(base - corr, -MAX_DC, MAX_DC)
            self.mL.dc(l); self.mR.dc(r)
            wait(1)
        self.brake(10)

    # -------- detección por reflectancia --------
    def drive_until_reflection_right(self, target_ref, power):
        tgt = self.gy.angle(); kP, kD = KP_FORWARD, KD_FORWARD
        last=0.0; clk=StopWatch()
        while True:
            cur = self.heading()
            err = _wrap180(tgt - cur)
            dt = max(clk.time(),1)/1000
            der = (err - last)/dt
            last = err; clk.reset()
            corr = kP*err + kD*der
            l = _clamp(power + corr, -MAX_DC, MAX_DC)
            r = _clamp(power - corr, -MAX_DC, MAX_DC)
            self.mL.dc(l); self.mR.dc(r)
            ref = self.sR.reflection()
            if (power < 0 and ref < target_ref) or (power > 0 and ref > target_ref):
                self.ev3.speaker.beep(1000, 100); break
            wait(1)
        self.brake(10)

    def drive_until_reflection_both(self, min_ref, max_ref, power):
        tgt = self.gy.angle(); kP, kD = KP_FORWARD, KD_FORWARD
        last=0.0; clk=StopWatch()
        while True:
            cur = self.heading()
            err = _wrap180(tgt - cur)
            dt = max(clk.time(),1)/1000
            der = (err - last)/dt
            last = err; clk.reset()
            corr = kP*err + kD*der
            l = _clamp(power + corr, -MAX_DC, MAX_DC)
            r = _clamp(power - corr, -MAX_DC, MAX_DC)
            self.mL.dc(l); self.mR.dc(r)
            refL = self.sL.reflection(); refR = self.sR.reflection()
            if (min_ref <= refL <= max_ref) and (min_ref <= refR <= max_ref):
                self.ev3.speaker.beep(1000, 100); break
            wait(1)
        self.brake(10)

    # -------- detección por color (ambos sensores) --------
    def drive_until_color_both(self, color_left, color_right, power, stable_ms=100, timeout_ms=6000):
        """Conduce recto (control de rumbo) hasta que S1==color_left y S2==color_right.
        Acepta Color.* o cadenas ('azul', 'rojo', ...). Requiere condición estable por stable_ms."""
        tgt = self.gy.angle(); kP, kD = KP_FORWARD, KD_FORWARD
        last = 0.0; clk = StopWatch(); guard = StopWatch(); stable = StopWatch(); prev_match = False
        # Normaliza colores
        cl_tgt = _coerce_color(color_left)
        cr_tgt = _coerce_color(color_right)
        while True:
            cur = self.heading()
            err = _wrap180(tgt - cur)
            dt = max(clk.time(),1)/1000
            der = (err - last)/dt
            last = err; clk.reset()
            corr = kP*err + kD*der
            l = _clamp(power + corr, -MAX_DC, MAX_DC)
            r = _clamp(power - corr, -MAX_DC, MAX_DC)
            self.mL.dc(l); self.mR.dc(r)

            # Coincidencia flexible: color o reflectancia segun configuracion
            match_left  = _match_color_or_reflection(self.sL, cl_tgt, side='L')
            match_right = _match_color_or_reflection(self.sR, cr_tgt, side='R')
            matched = match_left and match_right
            if matched:
                # Si stable_ms <= 0, detiene apenas detecta
                if (stable_ms is None) or (stable_ms <= 0):
                    self.brake(10)
                    self.ev3.speaker.beep(1000, 80)
                    break
                if not prev_match:
                    stable.reset()
                elif stable.time() >= stable_ms:
                    self.brake(10)
                    self.ev3.speaker.beep(1000, 80)
                    break
            prev_match = matched
            if guard.time() > timeout_ms:
                self.brake(10)
                break
            wait(1)

# ------------------ API en español (bloques) ------------------
kirby = Kirby()

NORTH = -90
EAST  = 0
SOUTH = 90
WEST  = 180

# Alias de motores para llamadas como bloquear(grip) / bloquear(garra)
grip  = kirby.grip
garra = kirby.garra

CFG = {
    'heading_alpha': 0.25,
    'forward_kp': 4.5,
    'forward_kd': 0.06,
    'err_deadband': 0.8,
    'min_dc': 32,
    'accel_ratio': 0.30,
    'line_kp': 1.0,
    'line_kd': 0.06,
    'line_base': 55,
}

def init(config=None):
    if config:
        for k, v in config.items():
            CFG[k] = v
    kirby.set_heading_filter(CFG['heading_alpha'])

def calibrate_gyro(wait_ms=1200):
    kirby.zero_gyro(wait_ms)

def go_straight(mm, speed=70, kp=None, kd=None, err_deadband=None, min_dc=None, ratio=None):
    if kp is None:  kp = CFG['forward_kp']
    if kd is None:  kd = CFG['forward_kd']
    if err_deadband is None: err_deadband = CFG['err_deadband']
    if min_dc is None: min_dc = CFG['min_dc']
    if ratio is None: ratio = CFG['accel_ratio']
    kirby.drive_mm(mm, max_power=speed, kp=kp, kd=kd, err_deadband=err_deadband, min_dc=min_dc, ratio=ratio)

def turn_to(angle_deg, power=60):
    kirby.turn_in_place(angle_deg, power=power)

def turn_by(delta_deg, power=60):
    # Usa ángulo crudo para coherencia con turn_in_place
    cur = float(kirby.gy.angle())
    kirby.turn_in_place(cur + delta_deg, power=power)

def follow_line_right_mm(mm, base=None, kp=None, kd=None, target=None, steer_sign=None):
    if base is None: base = CFG['line_base']
    if kp is None:   kp   = 0.9
    if kd is None:   kd   = 0.05
    if target is None: target = kirby.line_mid
    if steer_sign is None: steer_sign = 1.0
    # PD con filtro y límites para evitar tiriteo y falta de fuerza
    kirby.mL.reset_angle(0); kirby.mR.reset_angle(0)
    clk = StopWatch(); last_e = 0.0
    goal = kirby.deg_from_mm(mm)
    ref_f = kirby.sR.reflection()
    err_deadband = 1.0
    min_base = max(MIN_DC + 8, int(base))
    corr_limit = max(10, int(0.7 * base))
    alpha = 0.30  # filtro EMA de reflectancia
    while True:
        cur_deg = kirby.avg_drive_deg()
        if cur_deg >= goal: break
        ref = kirby.sR.reflection(); ref_f = alpha*ref_f + (1 - alpha)*ref
        e_raw = (target - ref_f)
        e = 0.0 if abs(e_raw) < err_deadband else e_raw
        dt = max(clk.time(),1)/1000
        de = (e - last_e)/dt
        last_e = e; clk.reset()
        corr = steer_sign * (kp*e + kd*de)
        # límites para evitar sacudidas
        if corr > corr_limit: corr = corr_limit
        if corr < -corr_limit: corr = -corr_limit
        eff_base = min_base
        l = _clamp(eff_base + corr, -MAX_DC, MAX_DC)
        r = _clamp(eff_base - corr, -MAX_DC, MAX_DC)
        kirby.mL.dc(l); kirby.mR.dc(r)
        wait(1)
    kirby.brake(10)

def go_straight_block_hold_current(mm, speed_pct=50, k=-0.7):
    """Mantiene el rumbo del momento (sin resetear) y avanza 'mm'.
    Control P puro sobre el ángulo crudo, igual al bloque.
    """
    sp = float(kirby.gy.angle())
    go_straight_block(mm, speed_pct=speed_pct, k=k, setpoint_deg=sp)

def drive_forever_block_hold_current(speed_pct=50, k=-0.7):
    """Mantiene el rumbo del momento y conduce indefinidamente.
    No altera el 0° absoluto de la calibración inicial.
    """
    sp = float(kirby.gy.angle())
    drive_forever_block(speed_pct=speed_pct, k=k, setpoint_deg=sp)

def follow_line_left_mm(mm, base=None, kp=None, kd=None, target=None, steer_sign=None):
    if base is None: base = CFG['line_base']
    if kp is None:   kp   = 0.9
    if kd is None:   kd   = 0.05
    if target is None: target = kirby.line_mid_L
    if steer_sign is None: steer_sign = 1.0
    kirby.mL.reset_angle(0); kirby.mR.reset_angle(0)
    clk = StopWatch(); last_e = 0.0
    goal = kirby.deg_from_mm(mm)
    ref_f = kirby.sL.reflection()
    err_deadband = 1.0
    min_base = max(MIN_DC + 8, int(base))
    corr_limit = max(10, int(0.7 * base))
    alpha = 0.30
    while True:
        cur_deg = kirby.avg_drive_deg()
        if cur_deg >= goal: break
        ref = kirby.sL.reflection(); ref_f = alpha*ref_f + (1 - alpha)*ref
        e_raw = (target - ref_f)
        e = 0.0 if abs(e_raw) < err_deadband else e_raw
        dt = max(clk.time(),1)/1000
        de = (e - last_e)/dt
        last_e = e; clk.reset()
        corr = steer_sign * (kp*e + kd*de)
        if corr > corr_limit: corr = corr_limit
        if corr < -corr_limit: corr = -corr_limit
        eff_base = min_base
        l = _clamp(eff_base + corr, -MAX_DC, MAX_DC)
        r = _clamp(eff_base - corr, -MAX_DC, MAX_DC)
        kirby.mL.dc(l); kirby.mR.dc(r)
        wait(1)
    kirby.brake(10)

def drive_until_reflection_right(target_ref, power, timeout_ms=5000):
    tgt = kirby.gy.angle(); kP, kD = KP_FORWARD, KD_FORWARD
    last=0.0; clk=StopWatch(); guard=StopWatch()
    while True:
        cur = kirby.heading()
        err = _wrap180(tgt - cur)
        dt = max(clk.time(),1)/1000
        der = (err - last)/dt
        last = err; clk.reset()
        corr = kP*err + kD*der
        l = _clamp(power + corr, -MAX_DC, MAX_DC)
        r = _clamp(power - corr, -MAX_DC, MAX_DC)
        kirby.mL.dc(l); kirby.mR.dc(r)
        ref = kirby.sR.reflection()
        crossed = (power < 0 and ref < target_ref) or (power > 0 and ref > target_ref)
        if crossed:
            kirby.brake(10); kirby.ev3.speaker.beep(1000, 80); break
        if guard.time() > timeout_ms:
            kirby.brake(10); break
        wait(1)

def drive_until_reflection_both(min_ref, max_ref, power, stable_ms=100, timeout_ms=6000):
    tgt = kirby.gy.angle(); kP, kD = KP_FORWARD, KD_FORWARD
    last=0.0; clk=StopWatch(); guard=StopWatch(); stable=StopWatch(); in_prev=False
    while True:
        cur = kirby.heading()
        err = _wrap180(tgt - cur)
        dt = max(clk.time(),1)/1000
        der = (err - last)/dt
        last = err; clk.reset()
        corr = kP*err + kD*der
        l = _clamp(power + corr, -MAX_DC, MAX_DC)
        r = _clamp(power - corr, -MAX_DC, MAX_DC)
        kirby.mL.dc(l); kirby.mR.dc(r)
        refL = kirby.sL.reflection(); refR = kirby.sR.reflection()
        in_range = (min_ref <= refL <= max_ref) and (min_ref <= refR <= max_ref)
        if in_range:
            if not in_prev:
                stable.reset()
            elif stable.time() >= stable_ms:
                kirby.brake(10); kirby.ev3.speaker.beep(1000, 80); break
        in_prev = in_range
        if guard.time() > timeout_ms:
            kirby.brake(10); break
        wait(1)

def drive_until_color_both(color_left, color_right, power, stable_ms=100, timeout_ms=6000):
    kirby.drive_until_color_both(color_left, color_right, power, stable_ms=stable_ms, timeout_ms=timeout_ms)

def garra_subir(grados_o_segundos, velocidad=60, bloqueado=False):
    speed = _pct_to_deg_s(velocidad)
    then_mode = Stop.HOLD if bloqueado else Stop.BRAKE
    mode, amount = _parse_val_degrees_or_seconds(grados_o_segundos)
    if mode == 'time': kirby.garra.run_time(speed, abs(amount), then=then_mode, wait=True)
    else: kirby.garra.run_angle(speed, abs(int(amount)), then=then_mode, wait=True)

def garra_bajar(grados_o_segundos, velocidad=60, bloqueado=False):
    speed = _pct_to_deg_s(velocidad)
    then_mode = Stop.HOLD if bloqueado else Stop.BRAKE
    mode, amount = _parse_val_degrees_or_seconds(grados_o_segundos)
    if mode == 'time': kirby.garra.run_time(-speed, abs(amount), then=then_mode, wait=True)
    else: kirby.garra.run_angle(-speed, abs(int(amount)), then=then_mode, wait=True)

def garra_mover_grados(grados, velocidad=60, bloqueado=False):
    speed = _pct_to_deg_s(velocidad)
    then_mode = Stop.HOLD if bloqueado else Stop.BRAKE
    kirby.garra.run_angle(speed if grados>=0 else -abs(speed), abs(int(grados)), then=then_mode, wait=True)

def grip_girar_grados(grados_o_segundos, velocidad=60, bloqueado=False):
    speed = _pct_to_deg_s(velocidad)
    then_mode = Stop.HOLD if bloqueado else Stop.BRAKE
    mode, amount = _parse_val_degrees_or_seconds(grados_o_segundos)
    if mode == 'time':
        dir_speed = speed if amount >= 0 else -speed
        kirby.grip.run_time(dir_speed, abs(amount), then=then_mode, wait=True)
    else:
        kirby.grip.run_angle(speed if amount>=0 else -abs(speed), abs(int(amount)), then=then_mode, wait=True)

# -------- bloqueo/desbloqueo de motores de herramienta --------
def _resolve_motor(ident):
    """Convierte 'garra'/'grip' o el propio objeto Motor en el motor correspondiente."""
    try:
        # Si ya es un Motor
        if isinstance(ident, Motor):
            return ident
    except Exception:
        pass
    try:
        s = str(ident).strip().lower()
    except Exception:
        s = ''
    if s in ('garra', 'arm', 'claw'):
        return kirby.garra
    if s in ('grip', 'pinza', 'agarre'):
        return kirby.grip
    return None

def bloquear(ident):
    """Bloquea (mantiene) el motor dado: 'garra' o 'grip'."""
    m = _resolve_motor(ident)
    if m is None:
        return
    try:
        m.hold()
    except Exception:
        try:
            m.brake()
        except Exception:
            pass

def desbloquear(ident):
    """Desbloquea (suelta) el motor dado: 'garra' o 'grip'."""
    m = _resolve_motor(ident)
    if m is None:
        return
    try:
        m.stop()  # comportamiento similar a COAST (libre)
    except Exception:
        try:
            # Alternativa: breve run_time con then=Stop.COAST si fuera necesario
            m.brake()
        except Exception:
            pass

def bloquear_garra():
    bloquear('garra')

def desbloquear_garra():
    desbloquear('garra')

def bloquear_grip():
    bloquear('grip')

def desbloquear_grip():
    desbloquear('grip')

def checkBluetoothButton():
    if Button.CENTER in kirby.ev3.buttons.pressed():
        kirby.ev3.speaker.beep(1000, 120)
        print("CENTER held - listo para pruebas.")

def checkLeftButton():
    if Button.LEFT in kirby.ev3.buttons.pressed():
        kirby.ev3.speaker.beep(800, 120)
        print("LEFT held - listo para pruebas.")

# -------- ayudas --------
def espera(tiempo):
    if isinstance(tiempo, str):
        txt = tiempo.strip().lower().replace(',', '.')
        if txt.endswith('s'):
            try:
                secs = float(txt[:-1]); wait(int(secs*1000)); return
            except Exception: pass
        try:
            ms = int(float(txt)); wait(ms); return
        except Exception: return
    else:
        try: wait(int(tiempo))
        except Exception: pass

def wait_ms(ms):
    espera(ms)

def wait_s(seconds):
    try:
        secs = float(seconds)
    except Exception:
        secs = 0.0
    wait(int(secs * 1000))

# Colores de conveniencia en español e inglés
# Permiten llamadas como: drive_until_color_both(azul, azul, 30)
# Usa `None`/`ninguno` para ignorar un sensor (comodín)
# Aliases de Color en español
negro    = Color.BLACK
azul     = Color.BLUE
verde    = Color.GREEN
amarillo = Color.YELLOW
rojo     = Color.RED
blanco   = Color.WHITE
marron   = Color.BROWN
ninguno  = None  # comodín: no exigir color en ese sensor

black    = Color.BLACK
blue     = Color.BLUE

def _coerce_color(c):
    # Si ya es Color o None
    if c is None or isinstance(c, Color):
        return c
    # Cadenas admitidas (ES/EN y variantes)
    try:
        s = str(c).strip().lower()
    except Exception:
        return None
    mapa = {
        'negro': Color.BLACK,
        'black': Color.BLACK,
        'azul': Color.BLUE,
        'blue': Color.BLUE,
        'verde': Color.GREEN,
        'green': Color.GREEN,
        'amarillo': Color.YELLOW,
        'yellow': Color.YELLOW,
        'rojo': Color.RED,
        'red': Color.RED,
        'blanco': Color.WHITE,
        'white': Color.WHITE,
        'marron': Color.BROWN,
        'marrón': Color.BROWN,
        'cafe': Color.BROWN,
        'café': Color.BROWN,
        'brown': Color.BROWN,
        'ninguno': None,
        'none': None,
        'cualquiera': None,
        'any': None,
    }
    return mapa.get(s, None)

def _match_color_or_reflection(sensor, desired, side='L'):
    """Devuelve True si el sensor cumple el color deseado. Si desired es None, es comodín.
    Si se activó la detección por reflectancia para BLACK/AZUL, compara reflection() <= umbral.
    side: 'L' para S1 (arriba), 'R' para S2 (abajo)."""
    # comodín: no exigir color
    if desired is None:
        return True
    # Selección por reflectancia para BLACK
    try:
        if desired == Color.BLACK and DETECT_BLACK_BY_REFLECTION:
            thr = BLACK_REF_THRESHOLD['L' if (str(side).upper() == 'L') else 'R']
            try:
                return sensor.reflection() <= thr
            except Exception:
                return False
        # Selección por reflectancia para BLUE
        if desired == Color.BLUE and DETECT_BLUE_BY_REFLECTION:
            thr = BLUE_REF_THRESHOLD['L' if (str(side).upper() == 'L') else 'R']
            try:
                return sensor.reflection() <= thr
            except Exception:
                return False
    except Exception:
        pass
    # Fallback: comparación por color
    try:
        return sensor.color() == desired
    except Exception:
        return False
def _pct_to_deg_s(pct, min_deg_s=90, max_deg_s=720):
    try:
        p = float(pct)
    except Exception:
        p = 60.0
    # Limita a 1..100 para que 100 sea el máximo
    if p < 1:
        p = 1
    if p > 100:
        p = 100
    return int(min_deg_s + (p - 1) * (max_deg_s - min_deg_s) / 99.0)

def _parse_val_degrees_or_seconds(val):
    if isinstance(val, str):
        txt = val.strip().lower().replace(',', '.')
        sign = 1
        if txt.startswith('-'): sign = -1; txt = txt[1:]
        if txt.endswith('s'):
            try: return ('time', int(float(txt[:-1]) * sign * 1000))
            except: return ('angle', 0)
    try: return ('angle', int(float(val)))
    except: return ('angle', 0)

# -------- seguidores: hasta rango en ambos sensores --------
def follow_line_right_until_reflection_both(min_ref, max_ref, base=None, kp=None, kd=None, target=None, steer_sign=None, stable_ms=100, timeout_ms=6000):
    """S2 sigue la línea y se detiene cuando S1 y S2 están dentro de [min,max] estable."""
    if base is None: base = CFG['line_base']
    if kp is None:   kp   = 0.9
    if kd is None:   kd   = 0.05
    if target is None: target = kirby.line_mid
    if steer_sign is None: steer_sign = 1.0

    clk = StopWatch(); last_e = 0.0
    ref_f = kirby.sR.reflection()
    alpha = 0.30         # filtro para S2 (seguidor)
    err_deadband = 1.0   # evitar tiriteo
    min_base = max(MIN_DC + 8, int(base))
    corr_limit = max(10, int(0.7 * base))
    stable = StopWatch(); in_prev = False; guard = StopWatch()

    while True:
        # PD con filtro en el sensor de seguimiento (S2)
        ref = kirby.sR.reflection(); ref_f = alpha*ref_f + (1 - alpha)*ref
        e_raw = (target - ref_f)
        e = 0.0 if abs(e_raw) < err_deadband else e_raw
        dt = max(clk.time(),1)/1000
        de = (e - last_e)/dt
        last_e = e; clk.reset()
        corr = steer_sign * (kp*e + kd*de)
        if corr > corr_limit: corr = corr_limit
        if corr < -corr_limit: corr = -corr_limit
        eff_base = min_base
        l = _clamp(eff_base + corr, -MAX_DC, MAX_DC)
        r = _clamp(eff_base - corr, -MAX_DC, MAX_DC)
        kirby.mL.dc(l); kirby.mR.dc(r)

        # Condición de parada estable: ambos sensores en rango
        refL = kirby.sL.reflection(); refR = kirby.sR.reflection()
        in_range = (min_ref <= refL <= max_ref) and (min_ref <= refR <= max_ref)
        if in_range:
            if not in_prev: stable.reset()
            elif stable.time() >= stable_ms:
                kirby.ev3.speaker.beep(1000, 80)
                break
        in_prev = in_range
        if guard.time() > timeout_ms:
            break
        wait(1)
    kirby.brake(10)

def follow_line_left_until_reflection_both(min_ref, max_ref, base=None, kp=None, kd=None, target=None, steer_sign=None, stable_ms=100, timeout_ms=6000):
    """S1 sigue la línea y se detiene cuando S1 y S2 están dentro de [min,max] estable."""
    if base is None: base = CFG['line_base']
    if kp is None:   kp   = 0.9
    if kd is None:   kd   = 0.05
    if target is None: target = kirby.line_mid_L
    if steer_sign is None: steer_sign = 1.0

    clk = StopWatch(); last_e = 0.0
    ref_f = kirby.sL.reflection()
    alpha = 0.30
    err_deadband = 1.0
    min_base = max(MIN_DC + 8, int(base))
    corr_limit = max(10, int(0.7 * base))
    stable = StopWatch(); in_prev = False; guard = StopWatch()

    while True:
        ref = kirby.sL.reflection(); ref_f = alpha*ref_f + (1 - alpha)*ref
        e_raw = (target - ref_f)
        e = 0.0 if abs(e_raw) < err_deadband else e_raw
        dt = max(clk.time(),1)/1000
        de = (e - last_e)/dt
        last_e = e; clk.reset()
        corr = steer_sign * (kp*e + kd*de)
        if corr > corr_limit: corr = corr_limit
        if corr < -corr_limit: corr = -corr_limit
        eff_base = min_base
        l = _clamp(eff_base + corr, -MAX_DC, MAX_DC)
        r = _clamp(eff_base - corr, -MAX_DC, MAX_DC)
        kirby.mL.dc(l); kirby.mR.dc(r)

        refL = kirby.sL.reflection(); refR = kirby.sR.reflection()
        in_range = (min_ref <= refL <= max_ref) and (min_ref <= refR <= max_ref)
        if in_range:
            if not in_prev: stable.reset()
            elif stable.time() >= stable_ms:
                kirby.ev3.speaker.beep(1000, 80)
                break
        in_prev = in_range
        if guard.time() > timeout_ms:
            break
        wait(1)
    kirby.brake(10)
def reset_angle_quick():
    """Reinicia el ángulo del giroscopio de forma inmediata (sin esperas).
    Equivale al bloque "reiniciar ángulo" del ejemplo.
    """
    try:
        kirby.gy.reset_angle(0)
    except Exception:
        pass

def go_straight_block(mm, speed_pct=50, k=-0.7, setpoint_deg=0.0):
    """Avanza 'mm' recto usando SOLO control P con giroscopio crudo.
    Emula el bloque: steering = k * (ángulo - setpoint), velocidad constante.
    - sin filtro de heading, sin derivada, sin rampa de aceleración.
    - 'k' por defecto -0.7 para coincidir con la captura.
    """
    # Preparación de encoders
    kirby.mL.reset_angle(0); kirby.mR.reset_angle(0)
    goal = kirby.deg_from_mm(mm)
    direction = 1 if mm >= 0 else -1
    base = int(abs(speed_pct))
    if base < MIN_DC: base = MIN_DC
    if base > MAX_DC: base = MAX_DC

    while True:
        cur_deg = kirby.avg_drive_deg()
        if cur_deg >= goal:
            break
        # Ángulo crudo sin filtrar
        ang = float(kirby.gy.angle())
        err = ang - float(setpoint_deg)
        corr = float(k) * err
        l = _clamp(direction*base + corr, -MAX_DC, MAX_DC)
        r = _clamp(direction*base - corr, -MAX_DC, MAX_DC)
        kirby.mL.dc(l); kirby.mR.dc(r)
        wait(1)
    kirby.brake(10)

def drive_forever_block(speed_pct=50, k=-0.7, setpoint_deg=0.0):
    """Conduce indefinidamente con control P puro sobre el ángulo crudo.
    Equivalente a "por siempre -> comenzar a mover (k*ángulo) a velocidad X%".
    Usa CTRL+C para detener desde consola o llama luego a kirby.brake().
    """
    base = int(abs(speed_pct))
    if base < MIN_DC: base = MIN_DC
    if base > MAX_DC: base = MAX_DC
    while True:
        ang = float(kirby.gy.angle())
        err = ang - float(setpoint_deg)
        corr = float(k) * err
        l = _clamp(base + corr, -MAX_DC, MAX_DC)
        r = _clamp(base - corr, -MAX_DC, MAX_DC)
        kirby.mL.dc(l); kirby.mR.dc(r)
        wait(1)

# NOTA: No añadimos variantes que “guarden el ángulo actual” para no
# modificar el marco de referencia absoluto (0°) fijado por la
# calibración inicial, y así evitar efectos colaterales en otras
# funciones que dependen de ángulos absolutos.
