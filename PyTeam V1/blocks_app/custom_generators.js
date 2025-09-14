// Generadores Python para bloques EV3/Pybricks
/* global Blockly */

(function(){
  function pyNum(n){ return Number.isFinite(n) ? String(n) : '0'; }
  function pyBool(b){ return b ? 'True' : 'False'; }
  function secondsLiteral(val){ return `'${val}s'`; }

  Blockly.Python['ev3_init_recommended'] = function(block){
    const code = "init({'heading_alpha':0.25,'forward_kp':4.5,'forward_kd':0.06,'err_deadband':0.8,'min_dc':32,'accel_ratio':0.30,'line_kp':1.0,'line_kd':0.06,'line_base':55})\n";
    return code;
  };

  Blockly.Python['ev3_calibrate_gyro'] = function(block){
    const ms = block.getFieldValue('MS');
    return `calibrate_gyro(${pyNum(+ms)})\n`;
  };

  Blockly.Python['ev3_go_straight'] = function(block){
    const mm = block.getFieldValue('MM');
    const sp = block.getFieldValue('SPEED');
    return `go_straight(${pyNum(+mm)}, speed=${pyNum(+sp)})\n`;
  };

  Blockly.Python['ev3_turn_to_dir'] = function(block){
    const dir = block.getFieldValue('DIR');
    const pwr = block.getFieldValue('POWER');
    return `turn_to(${dir}, ${pyNum(+pwr)})\n`;
  };

  Blockly.Python['ev3_turn_by'] = function(block){
    const deg = block.getFieldValue('DEG');
    const pwr = block.getFieldValue('POWER');
    return `turn_by(${pyNum(+deg)}, power=${pyNum(+pwr)})\n`;
  };

  Blockly.Python['ev3_follow_line_right'] = function(block){
    const mm = block.getFieldValue('MM');
    const base = block.getFieldValue('BASE');
    return `follow_line_right_mm(${pyNum(+mm)}, base=${pyNum(+base)})\n`;
  };

  Blockly.Python['ev3_drive_until_color_both'] = function(block){
    const left = block.getFieldValue('LEFT');
    const right = block.getFieldValue('RIGHT');
    const power = block.getFieldValue('POWER');
    const stable = block.getFieldValue('STABLE');
    // Usamos las constantes definidas en robot_functions.py (azul, negro, ...)
    return `drive_until_color_both(${left}, ${right}, ${pyNum(+power)}, stable_ms=${pyNum(+stable)})\n`;
  };

  Blockly.Python['ev3_wait_ms'] = function(block){
    const ms = block.getFieldValue('MS');
    return `espera(${pyNum(+ms)})\n`;
  };

  function genAmount(mode, amount){
    const m = (mode||'').toLowerCase();
    const v = +amount;
    if(m === 'segundos') return secondsLiteral(v);
    return pyNum(v);
  }

  Blockly.Python['ev3_garra_subir'] = function(block){
    const mode = block.getFieldValue('MODE');
    const amt = block.getFieldValue('AMOUNT');
    const vel = block.getFieldValue('VEL');
    const lock = block.getFieldValue('LOCK') === 'TRUE';
    const val = genAmount(mode, amt);
    return `garra_subir(${val}, ${pyNum(+vel)}, bloqueado=${pyBool(lock)})\n`;
  };

  Blockly.Python['ev3_garra_bajar'] = function(block){
    const mode = block.getFieldValue('MODE');
    const amt = block.getFieldValue('AMOUNT');
    const vel = block.getFieldValue('VEL');
    const lock = block.getFieldValue('LOCK') === 'TRUE';
    const val = genAmount(mode, amt);
    return `garra_bajar(${val}, ${pyNum(+vel)}, bloqueado=${pyBool(lock)})\n`;
  };

  Blockly.Python['ev3_grip_girar'] = function(block){
    const mode = block.getFieldValue('MODE');
    const amt = block.getFieldValue('AMOUNT');
    const vel = block.getFieldValue('VEL');
    const lock = block.getFieldValue('LOCK') === 'TRUE';
    const val = genAmount(mode, amt);
    return `grip_girar_grados(${val}, ${pyNum(+vel)}, bloqueado=${pyBool(lock)})\n`;
  };
})();

