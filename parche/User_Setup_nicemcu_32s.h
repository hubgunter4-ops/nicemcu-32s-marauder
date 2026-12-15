// User_Setup_nicemcu_32s.h
// TFT_eSPI setup para NiceMCU_32S DEV2.0 (NiceMCU-32S-DEV_2.8IPS)
// Pines tomados de NiceMCU-01/NiceMCU-32S-DEV_2.8IPS
// include/nicemcu/board_config.h (commit d4a4d29):
//   MOSI 13, SCLK 14, CS 15, DC 12, reset compartido 2, BL 25, 24 MHz,
//   color RGB con inversion activada en el driver de fabrica.
// OJO: no es el pinout CYD/JC2432W328C (ahi DC=2, MISO=12, BL=27).
// Aqui DC=12, asi que TFT_MISO no debe definirse en 12: el panel no
// tiene MISO conectado (miso_io_num = GPIO_NUM_NC en fabrica).

#define ST7789_DRIVER
#define TFT_WIDTH  240
#define TFT_HEIGHT 320
#define TFT_RGB_ORDER TFT_RGB
#define TFT_INVERSION_ON

#define TFT_MOSI 13
#define TFT_SCLK 14
#define TFT_CS   15
#define TFT_DC   12
#define TFT_RST   2
#define TFT_BL   25
#define TFT_BACKLIGHT_ON HIGH

// Tactil CST816D por I2C (SDA 33, SCL 32, INT 36, dir 0x15):
// no hay chip select SPI de tactil.
#define TOUCH_CS -1

#define LOAD_GLCD
#define LOAD_FONT2
#define LOAD_FONT4
#define LOAD_FONT6
#define LOAD_FONT7
#define LOAD_FONT8
#define LOAD_GFXFF
#define SMOOTH_FONT

// Fabrica usa 24 MHz; 27 MHz es el valor habitual Marauder/CYD.
// Empezar en 24 MHz por ser el valor confirmado del fabricante.
#define SPI_FREQUENCY       24000000
#define SPI_READ_FREQUENCY  20000000
#define SPI_TOUCH_FREQUENCY  2500000

#define USE_HSPI_PORT
