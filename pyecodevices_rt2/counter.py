"""Counter device class for GCE Ecodevices RT2."""

from __future__ import annotations

import warnings

from .const import RESPONSE_ENTRY, RESPONSE_SUCCESS_VALUE, RT2_API
from .ecodevices_rt2 import EcoDevicesRT2


class Counter:
    """Class representing the Counter."""

    def __init__(self, ecort2: EcoDevicesRT2, id: int) -> None:
        self._ecort2 = ecort2
        self._id = id
        self._value_get_link = RT2_API["counter"]["value"]["get"]["link"]
        self._value_get_entry = RT2_API["counter"]["value"]["get"]["entry"] % (self._id,)
        self._value_set_link = RT2_API["counter"]["value"]["set"]["link"]
        self._price_get_link = RT2_API["counter"]["price"]["get"]["link"]
        self._price_get_entry = RT2_API["counter"]["price"]["get"]["entry"] % (self._id,)

    def get_value(self, cached_ms: int | None = None) -> int | None:
        """Return the current Counter value."""
        value: int | None = self._ecort2.get_entry(
            self._value_get_link, self._value_get_entry, cached_ms=cached_ms
        )
        return value

    @property
    def value(self) -> int | None:
        """Return the current Counter value."""
        return self.get_value()

    @value.setter
    def value(self, value: int) -> None:
        """Modify the current Counter value."""
        self._set_counter(str(value))

    def _set_counter(self, payload: str) -> bool:
        """Send a counter update command and invalidate the counter cache."""
        response = self._ecort2.get(self._value_set_link % (self._id, payload), cached_ms=0)
        self._ecort2.invalidate_cache(self._value_get_link)
        return isinstance(response, dict) and response.get(RESPONSE_ENTRY) == RESPONSE_SUCCESS_VALUE

    def add(self, value: int) -> bool:
        """Add a value to the current Counter value."""
        return self._set_counter(f"+{value}")

    def subtract(self, value: int) -> bool:
        """Subtract a value from the current Counter value."""
        return self._set_counter(f"-{value}")

    def substrat(self, value: int) -> bool:
        """Deprecated alias for :meth:`subtract`."""
        warnings.warn(
            "Counter.substrat() is deprecated, use Counter.subtract() instead.",
            DeprecationWarning,
            stacklevel=2,
        )
        return self.subtract(value)

    def get_price(self, cached_ms: int | None = None) -> float | None:
        """Return the price of counter."""
        price: float | None = self._ecort2.get_entry(
            self._price_get_link, self._price_get_entry, cached_ms=cached_ms
        )
        return price

    @property
    def price(self) -> float | None:
        """Return the price of counter."""
        return self.get_price()
