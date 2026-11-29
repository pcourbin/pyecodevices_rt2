#!/usr/bin/env python
"""Integration tests for `pyecodevices_rt2` against a live EcoDevices RT2 device."""

from __future__ import annotations

import os
import time

import pytest
from click.testing import CliRunner
from dotenv import load_dotenv

from pyecodevices_rt2 import (
    X4FP,
    XTHL,
    Counter,
    DigitalInput,
    EcoDevicesRT2,
    EnOceanSensor,
    EnOceanSwitch,
    Post,
    Relay,
    SupplierIndex,
    Toroid,
    VirtualOutput,
    cli,
)
from pyecodevices_rt2.const import PRODUCT_ENTRY, PRODUCT_VALUE
from pyecodevices_rt2.exceptions import EcoDevicesRT2RequestError

load_dotenv()

ECORT2_HOST = os.environ.get("ECORT2_HOST", "")
ECORT2_PORT = int(os.environ.get("ECORT2_PORT", 80))
ECORT2_APIKEY = os.environ.get("ECORT2_APIKEY", "")


@pytest.fixture
def live_rt2() -> EcoDevicesRT2:
    """Create a live EcoDevicesRT2 client if credentials are configured."""
    if not ECORT2_APIKEY:
        pytest.skip("No ECORT2_APIKEY defined in environment for live GCE EcoDevices RT2 tests.")
    ecodevices = EcoDevicesRT2(ECORT2_HOST, ECORT2_PORT, ECORT2_APIKEY)
    assert ecodevices.ping()
    return ecodevices


@pytest.fixture
def live_rt2_cached() -> EcoDevicesRT2:
    """Create a live cached EcoDevicesRT2 client if credentials are configured."""
    if not ECORT2_APIKEY:
        pytest.skip("No ECORT2_APIKEY defined in environment for live GCE EcoDevices RT2 tests.")
    ecodevices = EcoDevicesRT2(ECORT2_HOST, ECORT2_PORT, ECORT2_APIKEY, cached_ms=10000)
    assert ecodevices.ping()
    return ecodevices


@pytest.mark.integration
def test_ecodevicesrt2(live_rt2: EcoDevicesRT2) -> None:
    assert isinstance(live_rt2.host, str)
    assert isinstance(live_rt2.port, int)
    assert isinstance(live_rt2.apikey, str)
    assert isinstance(live_rt2.apiurl, str)

    assert live_rt2.get("Index", "All", PRODUCT_ENTRY) == PRODUCT_VALUE

    with pytest.raises(EcoDevicesRT2RequestError):
        live_rt2.get("Index", "All", "EcoDevicesRT2RequestError")


@pytest.mark.integration
def test_ecodevicesrt2_cached(live_rt2_cached: EcoDevicesRT2) -> None:
    cached_ms = live_rt2_cached.cached_ms
    command_get = "Index=All"
    assert live_rt2_cached.get(command_get, command_value=None, command_entry=PRODUCT_ENTRY) == PRODUCT_VALUE
    last_call = live_rt2_cached._cached[command_get]["last_call"]
    time.sleep(1)
    assert live_rt2_cached.get(command_get, command_value=None, command_entry=PRODUCT_ENTRY) == PRODUCT_VALUE
    assert last_call == live_rt2_cached._cached[command_get]["last_call"]

    time.sleep(cached_ms / 1000)
    assert live_rt2_cached.get(command_get, command_value=None, command_entry=PRODUCT_ENTRY) == PRODUCT_VALUE
    assert (live_rt2_cached._cached[command_get]["last_call"] - last_call) > cached_ms

    last_call = live_rt2_cached._cached[command_get]["last_call"]
    time.sleep(2)
    assert (
        live_rt2_cached.get(command_get, command_value=None, command_entry=PRODUCT_ENTRY, cached_ms=0)
        == PRODUCT_VALUE
    )
    duration = live_rt2_cached._cached[command_get]["last_call"] - last_call
    assert 0 < duration < cached_ms

    before_ms = time.monotonic() * 1000
    live_rt2_cached.get_all_cached()
    for command in live_rt2_cached._cached:
        duration = live_rt2_cached._cached[command]["last_call"] - before_ms
        assert 0 < duration < 4000


@pytest.mark.integration
def test_counter(live_rt2: EcoDevicesRT2) -> None:
    wait = 1
    for x in range(1, 13):
        test = Counter(live_rt2, x)
        assert isinstance(test.value, int)
        assert isinstance(test.get_value(1), int)
        assert isinstance(test.price, (int, float))
        assert isinstance(test.get_price(1), (int, float))

    test = Counter(live_rt2, 1)
    actual = test.value
    assert actual is not None

    current = test.value
    assert current is not None
    assert test.add(5)
    time.sleep(wait)
    assert test.value == current + 5

    current = test.value
    assert current is not None
    assert test.subtract(10)
    time.sleep(wait)
    assert test.value == current - 10

    test.value = actual
    time.sleep(wait)
    assert test.value == actual


@pytest.mark.integration
def test_digitalinput(live_rt2: EcoDevicesRT2) -> None:
    for x in range(1, 13):
        test = DigitalInput(live_rt2, x)
        assert isinstance(test.status, bool)


@pytest.mark.integration
def test_enocean(live_rt2: EcoDevicesRT2) -> None:
    wait = 5
    for x in range(1, 24):
        test_sensor = EnOceanSensor(live_rt2, x)
        assert isinstance(test_sensor.value, (int, float))

    for x in range(1, 24):
        test_switch = EnOceanSwitch(live_rt2, x)
        assert isinstance(test_switch.status, bool)

    test = EnOceanSwitch(live_rt2, 2)
    actual = test.status
    assert actual is not None

    assert test.off() is True
    time.sleep(wait)
    assert test.status is False

    assert test.on() is True
    time.sleep(wait)
    assert test.status is True

    assert test.toggle() is True
    time.sleep(wait)
    assert test.status is False

    test.status = True
    time.sleep(wait)
    assert test.status is True

    test.status = actual
    time.sleep(wait)
    assert test.status == actual


@pytest.mark.integration
def test_post(live_rt2: EcoDevicesRT2) -> None:
    for x in range(1, 9):
        test = Post(live_rt2, x)
        assert isinstance(test.index, (int, float))
        assert isinstance(test.index_day, (int, float))
        assert isinstance(test.instant, (int, float))
        assert isinstance(test.price, (int, float))
        assert isinstance(test.price_day, (int, float))

    for x in range(1, 9):
        for y in range(1, 8):
            test = Post(live_rt2, x, y)
            assert isinstance(test.index, (int, float))
            assert isinstance(test.index_day, (int, float))
            assert isinstance(test.instant, (int, float))
            assert isinstance(test.price, (int, float))
            assert isinstance(test.price_day, (int, float))


@pytest.mark.integration
def test_relay(live_rt2: EcoDevicesRT2) -> None:
    wait = 1
    for x in range(1, 11):
        test = Relay(live_rt2, x)
        assert isinstance(test.status, bool)

    test = Relay(live_rt2, 1)
    current = test.status
    assert current is not None

    assert test.off() is True
    time.sleep(wait)
    assert test.status is False

    assert test.on() is True
    time.sleep(wait)
    assert test.status is True

    assert test.toggle() is True
    time.sleep(wait)
    assert test.status is False

    test.status = True
    time.sleep(wait)
    assert test.status is True

    test.status = current
    time.sleep(wait)
    assert test.status == current


@pytest.mark.integration
def test_supplierindex(live_rt2: EcoDevicesRT2) -> None:
    for x in range(1, 8):
        test = SupplierIndex(live_rt2, x)
        assert isinstance(test.value, (int, float))
        assert isinstance(test.price, (int, float))


@pytest.mark.integration
def test_toroid(live_rt2: EcoDevicesRT2) -> None:
    for x in range(1, 21):
        test = Toroid(live_rt2, x)
        assert isinstance(test.value, (int, float))
        assert isinstance(test.price, (int, float))


@pytest.mark.integration
def test_virtualoutput(live_rt2: EcoDevicesRT2) -> None:
    for x in range(1, 129):
        test = VirtualOutput(live_rt2, x)
        assert isinstance(test.status, bool)


@pytest.mark.integration
def test_x4fp(live_rt2: EcoDevicesRT2) -> None:
    wait = 5
    for x in range(1, 3):
        for y in range(1, 5):
            test = X4FP(live_rt2, x, y)
            assert test.mode in range(-1, 6)

    test = X4FP(live_rt2, 1, 1)
    actual = test.mode
    assert actual is not None

    for x in range(1, 6):
        test.mode = x
        time.sleep(wait)
        assert test.mode == x

    test.mode = actual
    time.sleep(wait)
    assert test.mode == actual


@pytest.mark.integration
def test_xthl(live_rt2: EcoDevicesRT2) -> None:
    for x in range(1, 3):
        test = XTHL(live_rt2, x)
        assert isinstance(test.humidity, (int, float))
        assert isinstance(test.luminosity, (int, float))
        assert isinstance(test.temperature, (int, float))


def test_command_line_interface() -> None:
    runner = CliRunner()
    result = runner.invoke(cli.main)
    assert result.exit_code == 0
    assert "pyecodevices_rt2.cli.main" in result.output
    help_result = runner.invoke(cli.main, ["--help"])
    assert help_result.exit_code == 0
    assert "--help  Show this message and exit." in help_result.output
