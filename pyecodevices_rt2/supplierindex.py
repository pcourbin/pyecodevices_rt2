"""SupplierIndex device class for GCE Ecodevices RT2."""

from __future__ import annotations

from .abstractsensor import AbstractSensor
from .const import RT2_API
from .ecodevices_rt2 import EcoDevicesRT2


class SupplierIndex(AbstractSensor):
    """Class representing the SupplierIndex."""

    def __init__(self, ecort2: EcoDevicesRT2, id: int) -> None:
        index_cfg = RT2_API["supplierindex"]["index"]["get"]
        super().__init__(ecort2, id, index_cfg["link"], index_cfg["entry"])

        price_cfg = RT2_API["supplierindex"]["price"]["get"]
        self._price_get_link = price_cfg["link"]
        self._price_get_entry = price_cfg["entry"] % (self._id,)

    def get_price(self, cached_ms: int | None = None) -> float | None:
        """Return the price of supplier index."""
        price: float | None = self._ecort2.get_entry(
            self._price_get_link, self._price_get_entry, cached_ms=cached_ms
        )
        return price

    @property
    def price(self) -> float | None:
        """Return the price of supplier index."""
        return self.get_price()
