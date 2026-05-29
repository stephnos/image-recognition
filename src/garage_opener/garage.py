"""Garage door relay on GPIO 26."""

from __future__ import annotations

import logging
import time

logger = logging.getLogger(__name__)


class GarageRelay:
    """LOW pulse ~2s then HIGH (matches class wiring)."""

    def __init__(self, relay_pin: int, pulse_seconds: float) -> None:
        import RPi.GPIO as GPIO

        self._gpio = GPIO
        self._pin = relay_pin
        self._pulse = pulse_seconds
        GPIO.setmode(GPIO.BCM)
        GPIO.setup(relay_pin, GPIO.OUT)
        GPIO.output(relay_pin, GPIO.HIGH)

    def pulse_button(self) -> None:
        logger.info("Pulsing garage relay on pin %s", self._pin)
        self._gpio.output(self._pin, self._gpio.LOW)
        time.sleep(self._pulse)
        self._gpio.output(self._pin, self._gpio.HIGH)

    def cleanup(self) -> None:
        self._gpio.cleanup(self._pin)
