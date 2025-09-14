// Definición de bloques personalizados EV3/Pybricks (en español)

/* global Blockly */

Blockly.defineBlocksWithJsonArray([
  {
    type: "ev3_init_recommended",
    message0: "inicializar (recomendado)",
    previousStatement: null,
    nextStatement: null,
    colour: 210,
    tooltip: "Aplica configuración recomendada de control",
  },
  {
    type: "ev3_calibrate_gyro",
    message0: "calibrar giroscopio %1 ms",
    args0: [
      { type: "field_number", name: "MS", value: 1200, min: 0 }
    ],
    previousStatement: null,
    nextStatement: null,
    colour: 210,
    tooltip: "Calibra y fija 0° con el robot quieto",
  },
  {
    type: "ev3_go_straight",
    message0: "avanzar recto %1 mm velocidad %2 %%",
    args0: [
      { type: "field_number", name: "MM", value: 300 },
      { type: "field_number", name: "SPEED", value: 50, min: 1, max: 100 }
    ],
    previousStatement: null,
    nextStatement: null,
    colour: 210,
    tooltip: "Avanza recto manteniendo rumbo con el giroscopio",
  },
  {
    type: "ev3_turn_to_dir",
    message0: "girar hacia %1 potencia %2",
    args0: [
      {
        type: "field_dropdown",
        name: "DIR",
        options: [
          ["NORTH", "NORTH"],
          ["EAST", "EAST"],
          ["SOUTH", "SOUTH"],
          ["WEST", "WEST"]
        ]
      },
      { type: "field_number", name: "POWER", value: 70, min: 1, max: 100 }
    ],
    previousStatement: null,
    nextStatement: null,
    colour: 210,
    tooltip: "Giro absoluto a una dirección cardinal",
  },
  {
    type: "ev3_turn_by",
    message0: "girar relativo %1 ° potencia %2",
    args0: [
      { type: "field_number", name: "DEG", value: 90 },
      { type: "field_number", name: "POWER", value: 70, min: 1, max: 100 }
    ],
    previousStatement: null,
    nextStatement: null,
    colour: 210,
    tooltip: "Giro relativo (usa rumbo actual como base)",
  },
  {
    type: "ev3_follow_line_right",
    message0: "seguir línea derecha %1 mm base %2",
    args0: [
      { type: "field_number", name: "MM", value: 500 },
      { type: "field_number", name: "BASE", value: 60, min: 1, max: 100 }
    ],
    previousStatement: null,
    nextStatement: null,
    colour: 210,
    tooltip: "Seguidor de línea con el sensor derecho",
  },
  {
    type: "ev3_drive_until_color_both",
    message0: "avanzar hasta color S1 %1 y S2 %2 potencia %3 estable (ms) %4",
    args0: [
      {
        type: "field_dropdown", name: "LEFT", options: [
          ["ninguno", "ninguno"], ["negro", "negro"], ["azul", "azul"],
          ["verde", "verde"], ["amarillo", "amarillo"], ["rojo", "rojo"],
          ["blanco", "blanco"], ["marron", "marron"]
        ]
      },
      {
        type: "field_dropdown", name: "RIGHT", options: [
          ["ninguno", "ninguno"], ["negro", "negro"], ["azul", "azul"],
          ["verde", "verde"], ["amarillo", "amarillo"], ["rojo", "rojo"],
          ["blanco", "blanco"], ["marron", "marron"]
        ]
      },
      { type: "field_number", name: "POWER", value: 35, min: -100, max: 100 },
      { type: "field_number", name: "STABLE", value: 100, min: 0 }
    ],
    previousStatement: null,
    nextStatement: null,
    colour: 300,
    tooltip: "Conduce recto hasta que ambos sensores coincidan con colores",
  },
  {
    type: "ev3_wait_ms",
    message0: "esperar %1 ms",
    args0: [{ type: "field_number", name: "MS", value: 300, min: 0 }],
    previousStatement: null,
    nextStatement: null,
    colour: 300,
    tooltip: "Retraso en milisegundos",
  },
  {
    type: "ev3_garra_subir",
    message0: "garra subir %1 %2 velocidad %3 bloqueado %4",
    args0: [
      { type: "field_dropdown", name: "MODE", options: [["grados","grados"],["segundos","segundos"]] },
      { type: "field_number", name: "AMOUNT", value: 400 },
      { type: "field_number", name: "VEL", value: 60, min: 1, max: 100 },
      { type: "field_checkbox", name: "LOCK", checked: false }
    ],
    previousStatement: null,
    nextStatement: null,
    colour: 120,
    tooltip: "Sube la garra por grados o segundos",
  },
  {
    type: "ev3_garra_bajar",
    message0: "garra bajar %1 %2 velocidad %3 bloqueado %4",
    args0: [
      { type: "field_dropdown", name: "MODE", options: [["grados","grados"],["segundos","segundos"]] },
      { type: "field_number", name: "AMOUNT", value: 400 },
      { type: "field_number", name: "VEL", value: 60, min: 1, max: 100 },
      { type: "field_checkbox", name: "LOCK", checked: false }
    ],
    previousStatement: null,
    nextStatement: null,
    colour: 120,
    tooltip: "Baja la garra por grados o segundos",
  },
  {
    type: "ev3_grip_girar",
    message0: "grip girar %1 %2 velocidad %3 bloqueado %4",
    args0: [
      { type: "field_dropdown", name: "MODE", options: [["grados","grados"],["segundos","segundos"]] },
      { type: "field_number", name: "AMOUNT", value: 90 },
      { type: "field_number", name: "VEL", value: 60, min: 1, max: 100 },
      { type: "field_checkbox", name: "LOCK", checked: false }
    ],
    previousStatement: null,
    nextStatement: null,
    colour: 120,
    tooltip: "Gira el grip por grados o segundos",
  }
]);

