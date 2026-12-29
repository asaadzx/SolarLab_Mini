"""Hardware and network configuration for the SolarLab Mini ESP32 firmware.

The OLED display and the INA219 sensor deliberately use two separate I2C buses:
the OLED is on I2C(0), while the INA219 is on I2C(1).
"""

AP_SSID = "SolarLab-Mini"       # Wi-Fi network name broadcast by the ESP32
AP_PASSWORD = "solarlab123"     # WPA password for that access point

# --- OLED display on I2C bus 0 (verified wiring) ---
OLED_SDA = 22                   # GPIO connected to the OLED SDA pin
OLED_SCL = 21                   # GPIO connected to the OLED SCL pin
OLED_ADDR = 0x3C                # I2C address reported by the SSD1306 module

# --- INA219 sensor on I2C bus 1 (verified wiring) ---
INA_SDA = 19                    # GPIO connected to the INA219 SDA pin
INA_SCL = 18                    # GPIO connected to the INA219 SCL pin
INA219_ADDR = 0x40              # I2C address reported by the INA219 module

# --- DS18B20 temperature sensor on 1-Wire ---
TEMP_PIN = 23                   # GPIO connected to the DS18B20 data pin

# --- B10K linear potentiometer for panel tilt angle ---
TILT_PIN = 34                   # ADC1 GPIO connected to the potentiometer wiper
TILT_ADC_MIN = 0                # Wiper ADC reading at 0 degrees (calibrate)
TILT_ADC_MAX = 4095             # Wiper ADC reading at 90 degrees (calibrate)
TILT_MAX_DEG = 90               # Panel tilt in degrees at the upper endpoint

POLLS = 1                       # Seconds between sensor reads and display updates
