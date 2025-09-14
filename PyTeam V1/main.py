#!/usr/bin/env pybricks-micropython

from robot_functions import *
turn_to(EAST, 70)

init({'heading_alpha':0.25,'forward_kp':4.5,'forward_kd':0.06,'err_deadband':0.8,'min_dc':32,'accel_ratio':0.30,'line_kp':1.0,'line_kd':0.06,'line_base':55})
calibrate_gyro(1200)
go_straight(15, speed=50)
turn_by(-90, power=70)
go_straight(70, speed=100)
