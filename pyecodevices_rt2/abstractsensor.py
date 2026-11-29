"""Abstract sensor base class for GCE Ecodevices RT2."""

from __future__ import annotations

from .ecodevices_rt2 import EcoDevicesRT2


class AbstractSensor:
    """Class representing an AbstractSensor."""

    def __init__(self, ecort2: EcoDevicesRT2, id: int, get_link: str, get_entry: str) -> None:
        self._ecort2 = ecort2
        self._id = id
        self._get_link = get_link
        self._get_entry = get_entry
        self._entry = self._get_entry % (self._id,)

    def get_value(self, cached_ms: int | None = None) -> float | None:
        """Return the current AbstractSensor value."""
        value: float | None = self._ecort2.get_entry(self._get_link, self._entry, cached_ms=cached_ms)
        return value

    @property
    def value(self) -> float | None:
        """Return the current AbstractSensor value."""
        return self.get_value()
