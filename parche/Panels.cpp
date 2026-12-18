#include "Panels.h"

#ifdef MARAUDER_NICEMCU_32S

#include <WiFi.h>
#include <WiFiClient.h>
#include <Wire.h>
#include <Preferences.h>
#include <time.h>

#include "Display.h"
#include "WiFiScan.h"
#include "SDInterface.h"
#include "settings.h"

extern Display display_obj;
extern WiFiScan wifi_scan_obj;
extern SDInterface sd_obj;
extern Settings settings_obj;
extern LinkedList<AirTag>* airtags;
extern LinkedList<BleDevice>* ble_devices;

namespace {

constexpr uint16_t TEAL = 0x07F3;
constexpr uint16_t TEAL_D = 0x03A2;
constexpr uint16_t MAG = 0xF81F;
constexpr uint16_t BG = 0x0000;
constexpr uint16_t GREY = 0x8410;
constexpr int W = 240;
constexpr int H = 320;

TFT_eSPI& tft() { return display_obj.tft; }

void header(const char* title) {
  tft().fillScreen(BG);
  tft().setTextWrap(false);
  tft().setFreeFont(NULL);
  tft().setTextSize(2);
  tft().setTextColor(TEAL, BG);
  tft().drawString(title, 8, 6, 1);
  tft().drawFastHLine(0, 30, W, MAG);
  tft().setTextSize(1);
}

void footer(const char* text) {
  tft().fillRect(0, H - 18, W, 18, BG);
  tft().drawFastHLine(0, H - 18, W, TEAL_D);
  tft().setTextSize(1);
  tft().setTextColor(GREY, BG);
  tft().drawCentreString(text, W / 2, H - 13, 1);
}

void line(int y, const String& text, uint16_t color = TFT_WHITE, int x = 8) {
  tft().setTextSize(1);
  tft().setTextColor(color, BG);
  tft().drawString(text.substring(0, 38), x, y, 1);
}

bool bootDown() {
  pinMode(0, INPUT_PULLUP);
  return digitalRead(0) == LOW;
}

// Espera salida: toque (tap sin arrastre), deslizar derecha o BOOT.
// Devuelve 1=toque, 2=BOOT/deslizar. timeout_ms=0 espera para siempre.
int waitExit(uint32_t timeout_ms = 0) {
  // Esperar a que se suelte cualquier toque/boton previo (anti-rebote).
  uint16_t x, y;
  uint32_t t0 = millis();
  while (display_obj.updateTouch(&x, &y) || bootDown()) {
    if (millis() - t0 > 1500) break;
    delay(10);
  }
  delay(120);
  const uint32_t start = millis();
  bool touching = false;
  uint16_t sx = 0, sy = 0, lx = 0, ly = 0;
  uint32_t touch_start = 0;
  bool boot_was = false;
  while (true) {
    if (timeout_ms && millis() - start >= timeout_ms) return 0;
    const bool now = display_obj.updateTouch(&x, &y) != 0;
    if (now && !touching) {
      touching = true;
      sx = lx = x; sy = ly = y;
      touch_start = millis();
    } else if (now && touching) {
      lx = x; ly = y;
    } else if (!now && touching) {
      touching = false;
      const int dx = (int)lx - (int)sx;
      const int dy = (int)ly - (int)sy;
      if (dx > 60 && abs(dy) < 60) return 2;          // deslizar derecha
      if (abs(dx) < 40 && abs(dy) < 40 &&
          millis() - touch_start < 800) return 1;    // tap
    }
    const bool b = bootDown();
    if (b && !boot_was) {
      delay(30);
      if (bootDown()) return 2;
    }
    boot_was = b;
    delay(15);
  }
}

bool ensureWiFi() {
  if (WiFi.status() == WL_CONNECTED) return true;
  if (settings_obj.getSavedWifiCount() == 0) return false;
  return wifi_scan_obj.joinSavedWiFi(false) &&
         WiFi.status() == WL_CONNECTED;
}

void noWiFiScreen(const char* title) {
  header(title);
  line(60, "Sin WiFi conectado.", TFT_YELLOW);
  line(84, "Guarda tu red en:");
  line(102, "WiFi > General > Join WiFi", TEAL);
  line(126, "y vuelve a este panel.");
  line(150, "Se usa la red guardada;", GREY);
  line(166, "ninguna clave va en el", GREY);
  line(182, "firmware.", GREY);
  footer("Toca o BOOT: salir");
  waitExit();
}

struct ApInfo {
  String essid;
  String bssid;
  int32_t rssi;
  int32_t channel;
  bool open;
};

int scanAps(ApInfo* out, int max_out) {
  WiFi.mode(WIFI_STA);
  const int n = WiFi.scanNetworks(false, true, false, 120);
  int count = 0;
  if (n > 0) {
    for (int i = 0; i < n && count < max_out; i++) {
      out[count].essid = WiFi.SSID(i);
      out[count].bssid = WiFi.BSSIDstr(i);
      out[count].rssi = WiFi.RSSI(i);
      out[count].channel = WiFi.channel(i);
      out[count].open = WiFi.encryptionType(i) == WIFI_AUTH_OPEN;
      count++;
    }
  }
  WiFi.scanDelete();
  return count;
}

}  // namespace

namespace FrijolPanels {

void canales() {
  header("Canales 2.4");
  line(60, "Escaneando redes...", TEAL);
  ApInfo aps[48];
  const int n = scanAps(aps, 48);
  header("Canales 2.4");
  int per[14] = {0};
  int best_rssi[14];
  for (int c = 0; c < 14; c++) best_rssi[c] = -127;
  for (int i = 0; i < n; i++) {
    const int c = aps[i].channel;
    if (c >= 1 && c <= 13) {
      per[c]++;
      if (aps[i].rssi > best_rssi[c]) best_rssi[c] = aps[i].rssi;
    }
  }
  int max_count = 1;
  for (int c = 1; c <= 13; c++) if (per[c] > max_count) max_count = per[c];
  for (int c = 1; c <= 13; c++) {
    const int y = 40 + (c - 1) * 17;
    line(y, String(c), per[c] ? TFT_WHITE : GREY, 8);
    const int bw = per[c] * 130 / max_count;
    tft().fillRect(34, y, bw, 11, c == 1 || c == 6 || c == 11 ? TEAL : MAG);
    tft().drawRect(34, y, 130, 11, TEAL_D);
    line(y, String(per[c]) + " red" +
         (per[c] ? " " + String(best_rssi[c]) + "dBm" : ""), GREY, 170);
  }
  // Recomendado entre 1/6/11 con menor solape ponderado.
  int rec = 1, rec_score = 1 << 30;
  const int cand[3] = {1, 6, 11};
  for (int k = 0; k < 3; k++) {
    int score = 0;
    for (int c = 1; c <= 13; c++) {
      const int d = abs(c - cand[k]);
      if (d < 5) score += per[c] * (5 - d);
    }
    if (score < rec_score) { rec_score = score; rec = cand[k]; }
  }
  line(268, "Redes: " + String(n) + "  Recomendado: canal " + String(rec),
       TFT_GREEN);
  footer("Toca o BOOT: salir");
  waitExit();
}

void redDefensiva() {
  header("Red defensiva");
  line(60, "Escaneando redes...", TEAL);
  ApInfo aps[48];
  const int n = scanAps(aps, 48);

  Preferences prefs;
  prefs.begin("frijolbase", true);
  const String base = prefs.getString("bssids", "");
  prefs.end();

  int open_count = 0, new_count = 0, twin_count = 0;
  int strongest = -1;
  for (int i = 0; i < n; i++) {
    if (aps[i].open) open_count++;
    if (strongest < 0 || aps[i].rssi > aps[strongest].rssi) strongest = i;
    if (base.length() && base.indexOf(aps[i].bssid) < 0) new_count++;
    for (int j = i + 1; j < n; j++)
      if (aps[i].essid.length() && aps[i].essid == aps[j].essid &&
          aps[i].bssid != aps[j].bssid) twin_count++;
  }

  header("Red defensiva");
  int y = 44;
  line(y, "Redes vistas: " + String(n)); y += 20;
  line(y, "Abiertas: " + String(open_count),
       open_count ? TFT_YELLOW : TFT_GREEN); y += 20;
  if (strongest >= 0) {
    line(y, "Mas fuerte: " + aps[strongest].essid.substring(0, 24), TEAL); y += 16;
    line(y, "  canal " + String(aps[strongest].channel) + "  " +
         String(aps[strongest].rssi) + " dBm", GREY); y += 22;
  }
  if (!base.length()) {
    line(y, "Sin linea base guardada.", TFT_YELLOW); y += 16;
    line(y, "Guarda la de tu casa para", GREY); y += 16;
    line(y, "detectar AP nuevos.", GREY); y += 22;
  } else {
    line(y, "AP nuevos vs base: " + String(new_count),
         new_count ? TFT_RED : TFT_GREEN); y += 20;
  }
  line(y, "SSID gemelos: " + String(twin_count),
       twin_count ? TFT_YELLOW : TFT_GREEN); y += 24;
  // Lista corta de abiertas/nuevas
  int shown = 0;
  for (int i = 0; i < n && shown < 5 && y < 258; i++) {
    const bool is_new = base.length() && base.indexOf(aps[i].bssid) < 0;
    if (!aps[i].open && !is_new) continue;
    line(y, String(is_new ? "! " : "o ") + aps[i].essid.substring(0, 26) +
         " " + String(aps[i].rssi), is_new ? TFT_RED : TFT_YELLOW);
    y += 16; shown++;
  }
  tft().fillRect(8, 268, 104, 26, TEAL_D);
  tft().setTextColor(TFT_WHITE, TEAL_D);
  tft().drawCentreString("Guardar base", 60, 276, 1);
  tft().fillRect(128, 268, 104, 26, 0x4000);
  tft().setTextColor(TFT_WHITE, 0x4000);
  tft().drawCentreString("Salir", 180, 276, 1);
  footer("Base en NVS de la placa");
  // Toque en boton guardar / salir / BOOT
  uint16_t x, ty;
  while (display_obj.updateTouch(&x, &ty) || bootDown()) delay(10);
  delay(120);
  while (true) {
    if (bootDown()) return;
    if (display_obj.updateTouch(&x, &ty)) {
      const uint16_t px = x, py = ty;
      while (display_obj.updateTouch(&x, &ty)) delay(10);
      if (py >= 268 && px < 120) {
        String joined;
        for (int i = 0; i < n; i++) {
          if (joined.length()) joined += ",";
          joined += aps[i].bssid;
        }
        Preferences p2;
        p2.begin("frijolbase", false);
        p2.putString("bssids", joined);
        p2.end();
        header("Red defensiva");
        line(90, "Linea base guardada:", TFT_GREEN);
        line(112, String(n) + " AP en NVS.", TEAL);
        footer("Toca o BOOT: salir");
        waitExit();
        return;
      }
      return;
    }
    delay(15);
  }
}

void ble() {
  header("Panel BLE");
  const int total = ble_devices ? ble_devices->size() : 0;
  const int tags = airtags ? airtags->size() : 0;
  if (total == 0 && tags == 0) {
    line(60, "Sin dispositivos BLE aun.", TFT_YELLOW);
    line(84, "Corre primero:");
    line(102, "Bluetooth > Sniffers >", TEAL);
    line(118, "BLE Sniff / FindMy Sniff", TEAL);
    line(142, "y vuelve a este panel.", GREY);
    footer("Toca o BOOT: salir");
    waitExit();
    return;
  }
  int trackers = 0;
  for (int i = 0; i < tags; i++) {
    const AirTag& t = airtags->get(i);
    if (t.is_airtag || t.is_fmna || t.is_dult) trackers++;
  }
  line(40, "BLE cercanos: " + String(total), TEAL);
  line(58, "Rastreadores: " + String(trackers),
       trackers ? TFT_RED : TFT_GREEN);
  // Top 9 por RSSI (seleccion simple)
  bool used[64] = {false};
  int y = 84;
  for (int k = 0; k < 9 && k < total; k++) {
    int best = -1;
    for (int i = 0; i < total && i < 64; i++) {
      if (used[i]) continue;
      if (best < 0 || ble_devices->get(i).rssi > ble_devices->get(best).rssi)
        best = i;
    }
    if (best < 0) break;
    if (best < 64) used[best] = true;
    const BleDevice& d = ble_devices->get(best);
    String name = d.name.length() ? d.name : d.device_type;
    if (!name.length()) name = "(sin nombre)";
    line(y, String(d.rssi) + " " + name.substring(0, 26),
         d.rssi > -60 ? TFT_GREEN : d.rssi > -80 ? TFT_YELLOW : GREY);
    y += 18;
  }
  if (trackers) line(262, "! Rastreador cerca: revisa", TFT_RED);
  footer("Toca o BOOT: salir");
  waitExit();
}

void contaia() {
  header("Panel ContaIA");
  line(60, "Conectando WiFi guardado...", TEAL);
  if (!ensureWiFi()) { noWiFiScreen("Panel ContaIA"); return; }
  const char* hosts[3] = {"contaia.site", "academy.contaia.site",
                          "api.contaia.site"};
  while (true) {
    header("Panel ContaIA");
    line(38, WiFi.SSID().substring(0, 24) + "  " + String(WiFi.RSSI()) + "dBm",
         GREY);
    int y = 64;
    for (int i = 0; i < 3; i++) {
      WiFiClient client;
      client.setTimeout(4000);
      const uint32_t t0 = millis();
      const bool ok = client.connect(hosts[i], 443);
      const uint32_t ms = millis() - t0;
      client.stop();
      tft().fillCircle(20, y + 10, 8, ok ? TFT_GREEN : TFT_RED);
      line(y, hosts[i], TFT_WHITE, 38);
      line(y + 16, ok ? "EN LINEA  " + String(ms) + " ms"
                      : "SIN RESPUESTA",
           ok ? TFT_GREEN : TFT_RED, 38);
      y += 52;
    }
    line(232, "Mide conexion TCP al", GREY);
    line(248, "puerto seguro 443.", GREY);
    footer("Toca: revisar  BOOT: salir");
    if (waitExit() != 1) return;
  }
}

void reloj() {
  header("Reloj");
  line(60, "Conectando WiFi guardado...", TEAL);
  if (!ensureWiFi()) { noWiFiScreen("Reloj"); return; }
  configTzTime("CST6", "pool.ntp.org", "time.google.com");
  struct tm tmv;
  header("Reloj");
  line(60, "Sincronizando NTP...", TEAL);
  const uint32_t t0 = millis();
  while (!getLocalTime(&tmv, 200) && millis() - t0 < 8000) delay(50);
  if (!getLocalTime(&tmv, 10)) {
    header("Reloj");
    line(70, "NTP no respondio.", TFT_YELLOW);
    footer("Toca o BOOT: salir");
    waitExit();
    return;
  }
  while (true) {
    getLocalTime(&tmv, 10);
    header("Reloj");
    char buf[32];
    strftime(buf, sizeof(buf), "%H:%M:%S", &tmv);
    tft().setTextSize(3);
    tft().setTextColor(TEAL, BG);
    tft().drawCentreString(buf, W / 2, 90, 1);
    tft().setTextSize(1);
    strftime(buf, sizeof(buf), "%d/%m/%Y", &tmv);
    line(150, String(buf), TFT_WHITE, 86);
    line(180, "America/Mexico_City", GREY, 52);
    line(206, WiFi.SSID().substring(0, 28), GREY, 30);
    footer("Toca o BOOT: salir");
    if (waitExit(1000) != 0) return;
  }
}

void sistema() {
  while (true) {
    header("Sistema / SD");
    int y = 44;
    line(y, "Firmware: Frijol 1.3.0", TEAL); y += 20;
    line(y, "Base: Marauder " + String(MARAUDER_VERSION)); y += 20;
    line(y, "Heap libre: " + String(ESP.getFreeHeap() / 1024) + " KB"); y += 20;
    const uint32_t s = millis() / 1000;
    line(y, "Encendida: " + String(s / 3600) + "h " +
         String((s / 60) % 60) + "m " + String(s % 60) + "s"); y += 20;
    line(y, "Temp chip: " + String(temperatureRead(), 1) + " C"); y += 20;
    line(y, "MAC: " + WiFi.macAddress()); y += 20;
    if (sd_obj.supported) {
      line(y, "SD: " + String((uint32_t)sd_obj.cardSizeMB) + " MB",
           TFT_GREEN); y += 20;
    } else {
      line(y, "SD: no detectada", TFT_YELLOW); y += 20;
    }
    line(y, "WiFi: " + String(WiFi.status() == WL_CONNECTED
         ? WiFi.SSID().substring(0, 20) : String("sin conectar"))); y += 20;
    line(y, "Splash: Horus neón", MAG);
    footer("Toca o BOOT: salir");
    if (waitExit(1000) != 0) return;
  }
}

void frijoloso() {
  header("Frijoloso");
  // Cachorro vectorial ligero (sin bitmap: el splash es Horus)
  tft().fillCircle(120, 120, 52, 0x2104);
  tft().fillCircle(74, 92, 20, 0x2104);
  tft().fillCircle(166, 92, 20, 0x2104);
  tft().drawCircle(120, 120, 52, TEAL);
  tft().fillCircle(100, 112, 6, TEAL);
  tft().fillCircle(140, 112, 6, TEAL);
  tft().fillCircle(120, 132, 8, MAG);
  tft().drawArc(120, 140, 22, 20, 20, 160, TEAL, BG);
  const int aps = 0;  // estado segun listas BLE/SD/WiFi
  const int ble_n = ble_devices ? ble_devices->size() : 0;
  String estado;
  if (WiFi.status() == WL_CONNECTED) estado = "Conectado y vigilando";
  else if (ble_n > 0) estado = "Olfateando Bluetooth";
  else if (!sd_obj.supported) estado = "Sin SD: modo ligero";
  else estado = "Listo para escanear";
  (void)aps;
  line(196, estado, TEAL, 34);
  line(222, "BLE vistos: " + String(ble_n), GREY, 74);
  line(242, "FrijolosoEdition", MAG, 70);
  footer("Toca o BOOT: salir");
  waitExit();
}

void sensores() {
  header("Sensores I2C");
  line(44, "Bus SDA33 / SCL32", GREY);
  int y = 70, found = 0;
  bool bme = false;
  for (uint8_t addr = 0x08; addr <= 0x77; addr++) {
    Wire.beginTransmission(addr);
    if (Wire.endTransmission() != 0) continue;
    found++;
    if (addr == 0x76 || addr == 0x77) bme = true;
    if (y < 240) {
      char buf[40];
      snprintf(buf, sizeof(buf), "0x%02X  %s", addr,
               addr == 0x15 ? "touch CST816D" :
               (addr == 0x76 || addr == 0x77) ? "BME280?" : "dispositivo");
      line(y, buf, addr == 0x15 ? GREY : TEAL);
      y += 18;
    }
  }
  line(248, "Encontrados: " + String(found), TFT_WHITE);
  line(266, bme ? "BME280 presente" : "BME280: no detectado",
       bme ? TFT_GREEN : TFT_YELLOW);
  footer("Toca o BOOT: salir");
  waitExit();
}

void modulos() {
  header("Modulos");
  int y = 44;
  line(y, "CC1101 sub-GHz", TEAL); y += 16;
  line(y, "  no detectado (sin sonda)", GREY); y += 16;
  line(y, "  SPI: SCK18 MISO19 MOSI23", GREY); y += 16;
  line(y, "  CS27 GDO0 22  3.3V", GREY); y += 24;
  line(y, "LoRa SX1276", TEAL); y += 16;
  line(y, "  no detectado (sin sonda)", GREY); y += 16;
  line(y, "  SPI compartido, CS17", GREY); y += 16;
  line(y, "  RST4 DIO0 26  antena!", GREY); y += 24;
  line(y, "NFC RC522", TEAL); y += 16;
  line(y, "  no detectado (sin sonda)", GREY); y += 16;
  line(y, "  SPI compartido, CS21", GREY); y += 16;
  line(y, "  RST22  3.3V", GREY); y += 24;
  line(y, "Sin modulo no se inventan", TFT_YELLOW); y += 16;
  line(y, "datos: panel honesto.", TFT_YELLOW);
  footer("Toca o BOOT: salir");
  waitExit();
}

void ayuda() {
  header("Ayuda navegacion");
  const char* rows[] = {
    "Desliza: moverte en lista",
    "Toca una fila: entrar",
    "BOOT corto: entrar",
    "BOOT largo: regresar",
    "Desliza derecha: regresar",
    "Zona arriba/abajo: pagina",
    "La lista gira al final",
    "Contador: tu posicion",
    "Recuerda donde estabas",
    "",
    "En paneles:",
    "Toca o BOOT para salir",
  };
  int y = 46;
  for (size_t i = 0; i < sizeof(rows) / sizeof(rows[0]); i++) {
    line(y, rows[i], i < 9 ? TFT_WHITE : GREY);
    y += 19;
  }
  footer("Toca o BOOT: salir");
  waitExit();
}

void calibracion() {
  const int pts[4][2] = {{24, 24}, {216, 24}, {216, 296}, {24, 296}};
  const char* names[4] = {"arriba-izq", "arriba-der", "abajo-der", "abajo-izq"};
  int dx_sum = 0, dy_sum = 0;
  for (int i = 0; i < 4; i++) {
    header("Calibracion touch");
    line(44, String("Toca la cruz ") + names[i], TEAL);
    line(62, "Punto " + String(i + 1) + " de 4", GREY);
    const int cx = pts[i][0], cy = pts[i][1];
    tft().drawFastHLine(cx - 14, cy, 29, MAG);
    tft().drawFastVLine(cx, cy - 14, 29, MAG);
    tft().drawCircle(cx, cy, 16, TEAL);
    uint16_t x, y;
    while (display_obj.updateTouch(&x, &y) || bootDown()) delay(10);
    delay(150);
    while (!display_obj.updateTouch(&x, &y)) {
      if (bootDown()) return;
      delay(15);
    }
    dx_sum += (int)x - cx;
    dy_sum += (int)y - cy;
    tft().fillCircle(x, y, 5, TFT_GREEN);
    delay(350);
  }
  header("Calibracion touch");
  line(70, "Desvio promedio:", TEAL);
  line(94, "X: " + String(dx_sum / 4) + " px");
  line(114, "Y: " + String(dy_sum / 4) + " px");
  line(146, "Espejo de ejes activo", GREY);
  line(164, "(CST816D digital: no se", GREY);
  line(180, "reescribe calibracion)", GREY);
  Preferences prefs;
  prefs.begin("frijolbase", false);
  prefs.putInt("cal_dx", dx_sum / 4);
  prefs.putInt("cal_dy", dy_sum / 4);
  prefs.end();
  line(210, "Guardado en NVS.", TFT_GREEN);
  footer("Toca o BOOT: salir");
  waitExit();
}

void acerca() {
  header("Acerca de");
  int y = 48;
  line(y, "Marauder Frijol 1.3.0", TEAL); y += 22;
  line(y, "Base Marauder " + String(MARAUDER_VERSION)); y += 20;
  line(y, "NiceMCU_32S DEV2.0"); y += 20;
  line(y, "ESP32 clasico 240x320"); y += 20;
  line(y, "ST7789 + CST816D"); y += 24;
  line(y, "Splash: Horus neón", MAG); y += 20;
  line(y, "Alterna: cachorro", GREY); y += 20;
  line(y, "FrijolosoEdition", GREY); y += 24;
  line(y, "Paneles defensivos y", TFT_WHITE); y += 18;
  line(y, "de utilidad. Hecho para", TFT_WHITE); y += 18;
  line(y, "Manuel.", TFT_WHITE);
  footer("Toca o BOOT: salir");
  waitExit();
}

}  // namespace FrijolPanels

#endif  // MARAUDER_NICEMCU_32S
