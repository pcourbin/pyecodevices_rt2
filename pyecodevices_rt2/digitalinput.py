"""DigitalInput device class for GCE Ecodevices RT2."""

from __future__ import annotations

from .const import RT2_API
from .ecodevices_rt2 import EcoDevicesRT2


class DigitalInput:
    """Class representing the DigitalInput."""

    def __init__(self, ecort2: EcoDevicesRT2, id: int) -> None:
        self._ecort2 = ecort2
        self._id = id
        self._value_get_link = RT2_API["digitalinput"]["status"]["get"]["link"]
        self._value_get_entry = RT2_API["digitalinput"]["status"]["get"]["entry"] % (self._id,)

    def get_status(self, cached_ms: int | None = None) -> bool | None:
        """Return the current DigitalInput status."""
        value = self._ecort2.get_entry(self._value_get_link, self._value_get_entry, cached_ms=cached_ms)
        return None if value is None else value == 1

    @property
    def status(self) -> bool | None:
        """Return the current DigitalInput status."""
        return self.get_status()
