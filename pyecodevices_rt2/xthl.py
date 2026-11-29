"""XTHL sensor device class for GCE Ecodevices RT2."""

from __future__ import annotations

from .const import RT2_API
from .ecodevices_rt2 import EcoDevicesRT2


class XTHL:
    """Class representing the XTHL."""

    def __init__(self, ecort2: EcoDevicesRT2, id: int) -> None:
        self._ecort2 = ecort2
        self._id = id

        api_cfg = RT2_API["xthl"]
        self._temperature_get_link = api_cfg["temperature"]["get"]["link"]
        self._temperature_get_entry = api_cfg["temperature"]["get"]["entry"] % (self._id,)
        self._humidity_get_link = api_cfg["humidity"]["get"]["link"]
        self._humidity_get_entry = api_cfg["humidity"]["get"]["entry"] % (self._id,)
        self._luminosity_get_link = api_cfg["luminosity"]["get"]["link"]
        self._luminosity_get_entry = api_cfg["luminosity"]["get"]["entry"] % (self._id,)

    def get_temperature(self, cached_ms: int | None = None) -> float | None:
        """Return the current XTHL temperature."""
        value: float | None = self._ecort2.get_entry(
            self._temperature_get_link, self._temperature_get_entry, cached_ms=cached_ms
        )
        return value

    @property
    def temperature(self) -> float | None:
        """Return the current XTHL temperature."""
        return self.get_temperature()

    def get_humidity(self, cached_ms: int | None = None) -> float | None:
        """Return the current XTHL humidity."""
        value: float | None = self._ecort2.get_entry(
            self._humidity_get_link, self._humidity_get_entry, cached_ms=cached_ms
        )
        return value

    @property
    def humidity(self) -> float | None:
        """Return the current XTHL humidity."""
        return self.get_humidity()

    def get_luminosity(self, cached_ms: int | None = None) -> float | None:
        """Return the current XTHL luminosity."""
        value: float | None = self._ecort2.get_entry(
            self._luminosity_get_link, self._luminosity_get_entry, cached_ms=cached_ms
        )
        return value

    @property
    def luminosity(self) -> float | None:
        """Return the current XTHL luminosity."""
        return self.get_luminosity()
