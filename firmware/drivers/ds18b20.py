"""DS18B20 temperature sensor driver for MicroPython.

Uses the built-in onewire and ds18x20 modules and reads the first sensor found
on the configured 1-Wire data pin. A conversion takes up to 750 ms, so the
caller starts it, waits, then reads the result.
"""

import ds18x20  # DS18x20 conversion and read helpers
import onewire  # 1-Wire bus protocol
from machine import Pin  # GPIO pin class


class DS18B20:
    """Read temperature in degrees Celsius from a DS18B20 on a 1-Wire bus."""

    def __init__(self, pin):
        """Open the 1-Wire bus and find a DS18B20; raise if none answers."""
        self.wire = onewire.OneWire(Pin(pin))  # 1-Wire bus on this GPIO
        self.sensor = ds18x20.DS18X20(self.wire)  # DS18x20 command helper
        self.roms = self.sensor.scan()  # ROM codes of devices on the bus
        if not self.roms:  # No sensor responded
            raise OSError('DS18B20 not found')  # Let the caller disable readings
        self.rom = self.roms[0]  # Use the first (normally only) sensor

    def start_conversion(self):
        """Trigger a temperature conversion (needs up to 750 ms before reading)."""
        self.sensor.convert_temp()  # Start conversion on the bus

    def read_temperature(self):
        """Return the last converted temperature in degrees Celsius."""
        return self.sensor.read_temp(self.rom)  # Read Celsius from scratchpad
