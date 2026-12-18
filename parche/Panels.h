#pragma once
#ifndef Panels_h
#define Panels_h

#include "configs.h"

#ifdef MARAUDER_NICEMCU_32S

// Paneles Frijol 1.3.0 para NiceMCU_32S: pantallas de utilidad/defensa
// integradas en Marauder. Todas salen con BOOT, toque o deslizar derecha
// (segun el panel; el pie de pantalla lo indica).
namespace FrijolPanels {
  void canales();
  void redDefensiva();
  void ble();
  void contaia();
  void reloj();
  void sistema();
  void frijoloso();
  void sensores();
  void modulos();
  void ayuda();
  void calibracion();
  void acerca();
}

#endif  // MARAUDER_NICEMCU_32S
#endif  // Panels_h
