// cst816_nicemcu.h
// Driver I2C minimo para el tactil CST816D de la NiceMCU_32S DEV2.0.
// Protocolo tomado del firmware de fabrica NiceMCU-01
// (src/nicemcu_display.cpp): direccion 0x15, registro de datos 0x02,
// paquete de 5 bytes [dedos, x_hi, x_lo, y_hi, y_lo], coordenadas
// nativas en vertical 240x320. Pines: SDA 33, SCL 32, INT 36,
// reset compartido con el panel en GPIO2 (pulso bajo 20 ms).
//
// Por que no SensorLib: SensorLib soporta CST816S/T/D y es buena
// libreria, pero meterla en el arbol de Marauder suma una dependencia
// grande (decenas de drivers) para leer 5 bytes por I2C. Este driver
// minimo sigue el mismo patron que el ft6336.h que Marauder ya usa
// para tactil capacitivo I2C (HAS_CAP_TOUCH) y no toca nada mas.
#pragma once

#include <Arduino.h>
#include <Wire.h>

namespace nicemcu_touch {

constexpr int kSda = 33;
constexpr int kScl = 32;
constexpr int kInterrupt = 36;
constexpr int kSharedReset = 2;
constexpr uint8_t kAddress = 0x15;
constexpr uint8_t kDataRegister = 0x02;

inline bool begin() {
  pinMode(kInterrupt, INPUT);
  // El reset es compartido con el panel: si TFT_eSPI ya pulso TFT_RST
  // (GPIO2) al iniciar, no repetir aqui para no reiniciar la pantalla.
  return Wire.begin(kSda, kScl, 400000);
}

// Lee coordenadas nativas (vertical, 240x320). Devuelve true si hay dedo.
inline bool read_raw(uint16_t* x, uint16_t* y) {
  Wire.beginTransmission(kAddress);
  Wire.write(kDataRegister);
  if (Wire.endTransmission(false) != 0) return false;
  if (Wire.requestFrom(kAddress, static_cast<uint8_t>(5)) != 5) {
    while (Wire.available() > 0) Wire.read();
    return false;
  }
  uint8_t packet[5];
  for (int i = 0; i < 5; ++i) packet[i] = static_cast<uint8_t>(Wire.read());
  if (packet[0] == 0) return false;
  *x = static_cast<uint16_t>(((packet[1] & 0x0F) << 8) | packet[2]);
  *y = static_cast<uint16_t>(((packet[3] & 0x0F) << 8) | packet[4]);
  return true;
}

// Convierte de nativo vertical (240x320) a la orientacion de Marauder.
// Marauder dibuja en apaisado 320x240 (rotation 1 en CYD). La formula
// sigue el mapeo verificado en placas ST7789+CST816 hermanas:
//   sx = ny ; sy = 239 - nx
// Si en la placa real sale espejado, probar rotation 3 con
//   sx = 319 - ny ; sy = nx
// y dejar la que coincida con las esquinas. NO CONFIRMADO en hardware.
inline bool read_landscape(uint16_t* sx, uint16_t* sy) {
  uint16_t nx = 0, ny = 0;
  if (!read_raw(&nx, &ny)) return false;
  if (nx > 239) nx = 239;
  if (ny > 319) ny = 319;
  *sx = ny;
  *sy = static_cast<uint16_t>(239 - nx);
  return true;
}

}  // namespace nicemcu_touch
