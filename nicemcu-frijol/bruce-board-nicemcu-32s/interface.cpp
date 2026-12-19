// NiceMCU_32S DEV2.0 para Bruce: ESP32 clasico, ST7789, CST816D I2C.
// Touch derivado del mapeo verificado en Marauder Frijol (espejar ambos
// ejes en vertical); tabla por rotacion NO confirmada aun en Bruce/placa.
#include "core/bus_HAL.h"
#include "core/powerSave.h"
#include "core/utils.h"
#include "hal/bright/bright.h"
#include "hal/device.h"
#include "hal/inputs/touch.h"
#include <Arduino.h>
#include <interface.h>

static DeviceTouch touchCfg() {
    DeviceTouch cfg;
    cfg.pin_sda = CST816S_I2C_CONFIG_SDA_IO_NUM;
    cfg.pin_scl = CST816S_I2C_CONFIG_SCL_IO_NUM;
    cfg.pin_rst = -1; // reset compartido GPIO2: ya lo pulsa TFT_RST
    cfg.pin_irq = CST816S_TOUCH_CONFIG_INT_GPIO_NUM;
    cfg.cst8xx_model = 1; // CST816/CST820/CST716
    // rotation:        0      1      2      3
    const bool swapXY[4] = {false, true, false, true};
    const bool mirrorX[4] = {true, true, false, false};
    const bool mirrorY[4] = {true, false, false, true};
    for (int i = 0; i < 4; i++) {
        cfg.SwapXY[i] = swapXY[i];
        cfg.MirrorX[i] = mirrorX[i];
        cfg.MirrorY[i] = mirrorY[i];
    }
    return cfg;
}

void _setup_gpio() {
    bruceConfigPins.rotation = 3;
    bruceConfigPins.outer_bus = {(gpio_num_t)18, (gpio_num_t)19, (gpio_num_t)23, (gpio_num_t)27};
    bruceConfigPins.PN532_bus = {(gpio_num_t)18, (gpio_num_t)19, (gpio_num_t)23, (gpio_num_t)27};
    bruceConfigPins.i2c_bus = {(gpio_num_t)33, (gpio_num_t)32};
    bruceConfigPins.sys_i2c = {(gpio_num_t)33, (gpio_num_t)32};
    setSysI2CBus(&Wire1);
    bruceConfigPins.uart_bus = {(gpio_num_t)3, (gpio_num_t)1};
    bruceConfigPins.gps_bus = {(gpio_num_t)3, (gpio_num_t)1};
    bruceConfigPins.badusb_bus = {(gpio_num_t)3, (gpio_num_t)1};
    bruceConfigPins.CC1101_bus = {
        (gpio_num_t)18, (gpio_num_t)19, (gpio_num_t)23, (gpio_num_t)27, (gpio_num_t)22, GPIO_NUM_NC
    };
    bruceConfigPins.NRF24_bus = {
        (gpio_num_t)18, (gpio_num_t)19, (gpio_num_t)23, (gpio_num_t)27, (gpio_num_t)22
    };
    // SD_CS=5 hipotesis heredada de Marauder; bus VSPI sin confirmar en placa.
    bruceConfigPins.SDCARD_bus = {(gpio_num_t)18, (gpio_num_t)19, (gpio_num_t)23, (gpio_num_t)5};
    bruceConfig.colorInverted = 0;
}

void _post_setup_gpio() {
    if (!hal_touch_init(touchCfg(), 0x15)) {
        Serial.println("CST816D not Started");
    } else {
        Serial.println("CST816D Started");
    }
    hal_bright_attach(TFT_BL);
    hal_bright_set(TFT_BL, 100);
    bruceConfig.colorInverted = 0;
    tft.invertDisplay(0);
    bruceConfigPins.gpsBaudrate = 9600;
}

void _setBrightness(uint8_t brightval) { hal_bright_set(TFT_BL, brightval); }

void InputHandler(void) {
    // Un toque = una pulsacion: sin esto, mantener el dedo
    // reinyectaba el toque cada 200ms (letras repetidas en el
    // teclado, opciones que se ejecutaban varias veces).
    // Se rearma solo cuando el dedo se levanta.
    static long d_tmp = 0;
    static bool touchDown = false;
    if (millis() - d_tmp > 60) {
        d_tmp = millis();
        BruceTouchPoint t;
        if (hal_touch_read(touchCfg(), t)) {
            if (!touchDown) {
                touchDown = true;
                hal_touch_apply(t);
            }
        } else {
            touchDown = false;
        }
    }
    checkPowerSaveTime();
    // BOOT (GPIO0) como OK, igual que en Marauder Frijol.
    if (digitalRead(0) == LOW) {
        if (!wakeUpScreen()) AnyKeyPress = true;
        SelPress = true;
        long tmp = millis();
        while ((millis() - tmp) < 200 && digitalRead(0) == LOW);
    }
}

void powerOff() {
    esp_sleep_enable_ext0_wakeup(GPIO_NUM_0, LOW);
    esp_deep_sleep_start();
}
void goToDeepSleep() { powerOff(); }
void checkReboot() {}
