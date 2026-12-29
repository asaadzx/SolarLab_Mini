"""Main application: read the INA219, update the OLED, and serve JSON over Wi-Fi.

Every peripheral is optional at startup so a missing or broken display/sensor
cannot stop the access point from coming online.
"""

import machine  # ESP32 hardware module (kept available for board-level access)
import time  # Provides sleep() and the timestamp used in the JSON payload
from machine import I2C, Pin  # I2C bus and GPIO pin classes
from drivers.ssd1306 import SSD1306  # Minimal OLED display driver
from drivers.ina219 import INA219  # Current, bus voltage, and power sensor driver
from drivers.ds18b20 import DS18B20  # DS18B20 temperature sensor driver
from drivers.tilt_pot import TiltPotentiometer  # B10K potentiometer tilt driver
from wifi_ap import start_ap  # Starts the SolarLab-Mini access point
from webserver import WebServer  # Serves the /data JSON response
import config  # Pin map, I2C addresses, and AP credentials

# Two independent I2C buses avoid address/pin conflicts between the two devices.
i2c_oled = I2C(0, scl=Pin(config.OLED_SCL), sda=Pin(config.OLED_SDA))  # Bus 0: display
i2c_ina = I2C(1, scl=Pin(config.INA_SCL), sda=Pin(config.INA_SDA))     # Bus 1: sensor
print('OLED bus scan:', [hex(x) for x in i2c_oled.scan()])  # List display I2C addresses
print('INA219 bus scan:', [hex(x) for x in i2c_ina.scan()])  # List sensor I2C addresses

# Display initialization is non-fatal: the AP and sensor can still work without it.
try:
    oled = SSD1306(128, 64, i2c_oled, addr=config.OLED_ADDR)  # 128x64 pixel display
    display_ok = True  # True means the display is safe to use in update()
except Exception as e:  # e is the OLED init error (for example ENODEV)
    print('OLED init error:', e)  # Report the problem on the serial console
    oled = None  # No display object available
    display_ok = False  # Skip display updates from now on

# Sensor initialization is non-fatal too, and the probe proves the chip answers.
try:
    ina = INA219(i2c_ina, addr=config.INA219_ADDR)  # Sensor object on I2C bus 1
    ina.get_bus_voltage()  # Probe: a dead/absent chip raises here
    sensor_ok = True  # True means sensor readings are trustworthy
except Exception as e:  # e is the INA219 init or probe error
    print('INA219 init error:', e)  # Report the problem on the serial console
    ina = None  # No sensor object available
    sensor_ok = False  # Served readings will stay at zero

# Temperature sensor initialization is non-fatal like the other peripherals.
try:
    temp = DS18B20(config.TEMP_PIN)  # DS18B20 on the configured 1-Wire pin
    temp_ok = True  # True means temperature readings are trustworthy
except Exception as e:  # e is the DS18B20 init or scan error
    print('DS18B20 init error:', e)  # Report the problem on the serial console
    temp = None  # No temperature sensor object available
    temp_ok = False  # Served temperature will stay at zero

# Tilt potentiometer initialization is non-fatal like the other peripherals.
try:
    tilt = TiltPotentiometer(  # B10K potentiometer on an ADC1 pin
        config.TILT_PIN, config.TILT_ADC_MIN, config.TILT_ADC_MAX, config.TILT_MAX_DEG
    )
    tilt_ok = True  # True means tilt readings are available
except Exception as e:  # e is the potentiometer init error
    print('Tilt potentiometer init error:', e)  # Report the problem on the serial console
    tilt = None  # No tilt object available
    tilt_ok = False  # Served tilt will stay at zero

# Wi-Fi AP is started even if a peripheral failed, so /data remains reachable.
ap = start_ap()  # ap is the active network.WLAN access-point object

# Latest readings shared with the webserver. Replacing the whole dict at once
# avoids the server ever seeing a half-updated voltage/current/power set.
data = {'voltage': 0, 'current': 0, 'power': 0, 'temperature': 0,
        'tilt_deg': 0, 'timestamp': 0}


def get_data():
    """Return the latest reading dict to the webserver callback."""
    return data  # Current snapshot: voltage, current, power, temperature, tilt, timestamp


server = WebServer(get_data)  # HTTP server that asks get_data() for each reply


def update():
    """Sample each sensor once, store the snapshot, and redraw the OLED."""
    global data  # We replace the module-level snapshot dict here
    v = data['voltage']  # v: volts; keep the last valid value on read errors
    i = data['current']  # i: amps; keep the last valid value on read errors
    p = data['power']    # p: watts; keep the last valid value on read errors
    t = data['temperature']  # t: °C; keep the last valid value on read errors
    a = data['tilt_deg']  # a: tilt°; keep the last valid value on read errors
    if sensor_ok:  # Only touch the sensor object if init succeeded
        try:
            new_v = ina.get_bus_voltage()  # Bus voltage in volts
            new_i = ina.get_current()      # Shunt-derived current in amps
            v, i = new_v, new_i  # Commit voltage and current together
            p = v * i if v and i else 0  # Power in watts, or 0 if either is zero
        except Exception as e:  # e is a runtime I2C/read error
            print('sensor read error:', e)  # Keep serving the last valid values
    if temp_ok:  # Only read the temperature sensor if init succeeded
        try:
            t = temp.read_temperature()  # Last converted temperature in °C
        except Exception as e:  # e is a runtime 1-Wire read error
            print('temperature read error:', e)  # Keep the last valid temperature
    if tilt_ok:  # Only read the potentiometer if init succeeded
        try:
            a = tilt.get_angle()  # Panel tilt in degrees
        except Exception as e:  # e is a runtime ADC read error
            print('tilt read error:', e)  # Keep the last valid tilt angle
    data = {'voltage': round(v, 3), 'current': round(i, 3),
            'power': round(p, 3), 'temperature': round(t, 1),
            'tilt_deg': round(a, 1), 'timestamp': time.time()}  # Atomic snapshot
    try:
        if display_ok:  # Only touch the display object if init succeeded
            oled.fill(0)  # Clear the frame buffer to black
            oled.text('SolarLab Mini', 0, 0)  # Title on the first text row
            oled.text('V:{:.2f}V'.format(v), 0, 8)  # Voltage on the next row
            oled.text('I:{:.3f}A'.format(i), 0, 16)  # Current on the next row
            oled.text('P:{:.2f}W'.format(p), 0, 24)  # Power on the next row
            oled.text('T:{:.1f}C'.format(t), 0, 32)  # Temperature on the left
            oled.text('A:{:.0f}deg'.format(a), 72, 32)  # Tilt angle on the right
            oled.text('(:', 0, 40)  # Cute face under the readings
            # '3 lesson learned !' is 18 chars, so a 7 px advance fits 128 px.
            for index, char in enumerate('3 lesson learned !'):
                oled.text(char, index * 7, 56)  # 3 plus the lesson after one blank row
            oled.show()  # Push the frame buffer to the physical display
    except Exception as e:  # e is a runtime display/I2C error
        print('display error:', e)  # A bad display must not stop the server


# Main loop: start the DS18B20 conversion, wait 750 ms so the reading is ready,
# then sample, serve at most one client, and finish the one-second interval.
while True:
    if temp_ok:  # Only trigger conversion if the sensor initialized
        temp.start_conversion()  # DS18B20 conversion takes up to 750 ms
    time.sleep_ms(750)  # Wait for the temperature reading before showing it
    update()  # Refresh data and OLED
    server.handle_once()  # Answer one HTTP request if one is waiting
    time.sleep(0.25)  # Complete the one-second polling interval
