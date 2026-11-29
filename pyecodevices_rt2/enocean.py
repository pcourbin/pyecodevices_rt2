"""EnOcean device classes for GCE Ecodevices RT2."""

from __future__ import annotations

from .abstractsensor import AbstractSensor
from .abstractswitch import AbstractSwitch
from .const import RT2_API
from .ecodevices_rt2 import EcoDevicesRT2


class EnOceanSwitch(AbstractSwitch):
    """Class representing the EnOceanSwitch."""

    def __init__(self, ecort2: EcoDevicesRT2, id: int) -> None:
        cfg = RT2_API["enocean_switch"]["value"]
        super().__init__(
            ecort2,
            id,
            cfg["get"]["link"],
            cfg["get"]["entry"],
            cfg["set"]["link_on"],
            cfg["set"]["link_off"],
            cfg["set"]["link_toggle"],
        )


class EnOceanSensor(AbstractSensor):
    """Class representing the EnOceanSensor."""

    def __init__(self, ecort2: EcoDevicesRT2, id: int) -> None:
        cfg = RT2_API["enocean_sensor"]["value"]["get"]
        super().__init__(ecort2, id, cfg["link"], cfg["entry"])
