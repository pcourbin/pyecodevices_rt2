"""VirtualOutput device class for GCE Ecodevices RT2."""

from __future__ import annotations

from .abstractswitch import AbstractSwitch
from .const import RT2_API
from .ecodevices_rt2 import EcoDevicesRT2


class VirtualOutput(AbstractSwitch):
    """Class representing the VirtualOutput."""

    def __init__(self, ecort2: EcoDevicesRT2, id: int) -> None:
        cfg = RT2_API["virtualoutput"]["value"]
        super().__init__(
            ecort2,
            id,
            cfg["get"]["link"],
            cfg["get"]["entry"],
            cfg["set"]["link_on"],
            cfg["set"]["link_off"],
            cfg["set"]["link_toggle"],
        )
