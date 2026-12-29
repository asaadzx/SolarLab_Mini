"""B10K linear potentiometer tilt sensor for MicroPython.

The potentiometer is wired as a voltage divider between 3V3 and GND. The wiper
voltage on an ADC1 pin is proportional to shaft angle, and two calibration
endpoints map raw ADC counts to panel tilt in degrees.
"""

from machine import ADC  # ADC class for reading the wiper voltage


class TiltPotentiometer:
    """Convert a potentiometer wiper ADC reading into a panel tilt angle."""

    def __init__(self, pin, adc_min=0, adc_max=4095, max_deg=90):
        """Attach to an ADC pin with calibrated endpoints and full-scale angle."""
        self.adc = ADC(pin)  # ADC on the potentiometer wiper pin
        self.adc.atten(ADC.ATTN_11DB)  # Measure the full 0..3V3 range
        self.adc_min = adc_min  # Raw reading at 0 degrees of tilt
        self.adc_max = adc_max  # Raw reading at max_deg degrees of tilt
        self.max_deg = max_deg  # Tilt angle at the upper calibration point

    def get_angle(self):
        """Return panel tilt in degrees, clamped to 0..max_deg."""
        raw = self.adc.read()  # 12-bit wiper reading (0..4095)
        span = self.adc_max - self.adc_min  # Raw counts over the tilt range
        if span <= 0:  # Guard against reversed or identical calibration points
            return 0.0
        ratio = (raw - self.adc_min) / span  # Fraction of the calibrated range
        ratio = min(1.0, max(0.0, ratio))  # Clamp outside the endpoints
        return ratio * self.max_deg  # Degrees of panel tilt
