"""X4FP (pilot-wire heater) device class for GCE Ecodevices RT2."""

from __future__ import annotations

from .const import RESPONSE_ENTRY, RESPONSE_SUCCESS_VALUE, RT2_API
from .ecodevices_rt2 import EcoDevicesRT2
from .exceptions import EcoDevicesRT2RequestError


class X4FP:
    """Class representing the X4FP."""

    def __init__(self, ecort2: EcoDevicesRT2, module_id: int, zone_id: int) -> None:
        if module_id < 1 or not 1 <= zone_id <= 4:
            raise ValueError(
                f"Invalid X4FP module_id ({module_id}) or zone_id ({zone_id}); "
                "expected module_id >= 1 and 1 <= zone_id <= 4"
            )
        self._ecort2 = ecort2
        self._module_id = module_id
        self._zone_id = zone_id
        self._fp_value = (self._module_id - 1) * 4 + self._zone_id

        api_cfg = RT2_API["x4fp"]["value"]
        self._value_get_link = api_cfg["get"]["link"]
        self._value_get_entry = api_cfg["get"]["entry"] % (self._module_id, self._zone_id)
        self._value_set_link = api_cfg["set"]["link"]
        self._value_get_convert = api_cfg["get"]["convert"]

    def get_mode(self, cached_ms: int | None = None) -> int | None:
        """Return the current X4FP mode."""
        raw_mode = self._ecort2.get_entry(self._value_get_link, self._value_get_entry, cached_ms=cached_ms)
        if raw_mode is None:
            return None
        if raw_mode not in self._value_get_convert:
            raise EcoDevicesRT2RequestError(
                f"Ecodevices RT2 API error, unknown mode {raw_mode!r} "
                f"for FP extension {self._module_id}, Zone {self._zone_id}"
            )
        return int(self._value_get_convert[raw_mode])

    @property
    def mode(self) -> int | None:
        """Return the current X4FP mode."""
        return self.get_mode()

    @mode.setter
    def mode(self, value: int) -> None:
        """Change the current X4FP mode."""
        if isinstance(value, bool) or not isinstance(value, int) or not 0 <= value <= 5:
            raise EcoDevicesRT2RequestError(
                f"Ecodevices RT2 API error, unable to change the mode for FP extension {self._module_id}, "
                f"Zone {self._zone_id} to {value}"
            )
        response = self._ecort2.get(self._value_set_link % (self._fp_value, value), cached_ms=0)
        self._ecort2.invalidate_cache(self._value_get_link)
        if not isinstance(response, dict) or response.get(RESPONSE_ENTRY) != RESPONSE_SUCCESS_VALUE:
            raise EcoDevicesRT2RequestError(
                f"Ecodevices RT2 API error, unable to change the mode for FP extension {self._module_id}, "
                f"Zone {self._zone_id} to {value}"
            )
