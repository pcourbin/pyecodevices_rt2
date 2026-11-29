"""Get information from GCE Ecodevices RT2."""

from __future__ import annotations

from .abstractsensor import AbstractSensor
from .abstractswitch import AbstractSwitch
from .counter import Counter
from .digitalinput import DigitalInput
from .ecodevices_rt2 import EcoDevicesRT2
from .enocean import EnOceanSensor, EnOceanSwitch
from .post import Post
from .relay import Relay
from .supplierindex import SupplierIndex
from .toroid import Toroid
from .virtualoutput import VirtualOutput
from .x4fp import X4FP
from .xthl import XTHL

__author__ = """Pierre COURBIN"""
__email__ = "pierre.courbin@gmail.com"
__version__ = "1.3.4"

__all__ = [
    "X4FP",
    "XTHL",
    "AbstractSensor",
    "AbstractSwitch",
    "Counter",
    "DigitalInput",
    "EcoDevicesRT2",
    "EnOceanSensor",
    "EnOceanSwitch",
    "Post",
    "Relay",
    "SupplierIndex",
    "Toroid",
    "VirtualOutput",
]
