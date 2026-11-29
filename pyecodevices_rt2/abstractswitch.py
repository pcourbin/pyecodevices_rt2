"""Abstract switch base class for GCE Ecodevices RT2."""

from __future__ import annotations

from .const import RESPONSE_ENTRY, RESPONSE_SUCCESS_VALUE
from .ecodevices_rt2 import EcoDevicesRT2


class AbstractSwitch:
    """Class representing an AbstractSwitch."""

    def __init__(
        self,
        ecort2: EcoDevicesRT2,
        id: int,
        get_link: str,
        get_entry: str,
        on_link: str,
        off_link: str,
        toggle_link: str,
    ) -> None:
        self._ecort2 = ecort2
        self._id = id
        self._get_link = get_link
        self._get_entry = get_entry
        self._entry = self._get_entry % (self._id,)
        self._on_link = on_link
        self._off_link = off_link
        self._toggle_link = toggle_link

    def get_status(self, cached_ms: int | None = None) -> bool | None:
        """Return the current AbstractSwitch status."""
        value = self._ecort2.get_entry(self._get_link, self._entry, cached_ms=cached_ms)
        return None if value is None else value == 1

    @property
    def status(self) -> bool | None:
        """Return the current AbstractSwitch status."""
        return self.get_status()

    @status.setter
    def status(self, value: bool) -> None:
        """Set the AbstractSwitch status."""
        if value:
            self.on()
        else:
            self.off()

    def _execute_action(self, link_template: str) -> bool:
        """Send an action command and invalidate the switch status cache."""
        response = self._ecort2.get(link_template % (self._id,), cached_ms=0)
        self._ecort2.invalidate_cache(self._get_link)
        return isinstance(response, dict) and response.get(RESPONSE_ENTRY) == RESPONSE_SUCCESS_VALUE

    def on(self) -> bool:
        """Turn on the AbstractSwitch."""
        return self._execute_action(self._on_link)

    def off(self) -> bool:
        """Turn off the AbstractSwitch."""
        return self._execute_action(self._off_link)

    def toggle(self) -> bool:
        """Toggle the AbstractSwitch."""
        return self._execute_action(self._toggle_link)
