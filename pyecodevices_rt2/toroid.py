"""Toroid device class for GCE Ecodevices RT2."""

from __future__ import annotations

from .const import RT2_API
from .ecodevices_rt2 import EcoDevicesRT2


class Toroid:
    """Class representing the Toroid."""

    def __init__(self, ecort2: EcoDevicesRT2, id: int) -> None:
        self._ecort2 = ecort2
        self._id = id

        self._index_get_link = RT2_API["toroid"]["index"]["get"]["link"]
        self._index_get_entry = RT2_API["toroid"]["index"]["get"]["entry"] % (self._id,)
        self._price_get_link = RT2_API["toroid"]["price"]["get"]["link"]
        self._price_get_entry = RT2_API["toroid"]["price"]["get"]["entry"] % (self._id,)

    def get_value(self, cached_ms: int | None = None) -> float | None:
        """Return the index of toroid."""
        value: float | None = self._ecort2.get_entry(
            self._index_get_link, self._index_get_entry, cached_ms=cached_ms
        )
        return value

    @property
    def value(self) -> float | None:
        """Return the index of toroid."""
        return self.get_value()

    def get_price(self, cached_ms: int | None = None) -> float | None:
        """Return the price of toroid."""
        price: float | None = self._ecort2.get_entry(
            self._price_get_link, self._price_get_entry, cached_ms=cached_ms
        )
        return price

    @property
    def price(self) -> float | None:
        """Return the price of toroid."""
        return self.get_price()
