"""Unit tests for pyecodevices_rt2 using mocked HTTP responses."""

from __future__ import annotations

import unittest
from concurrent.futures import ThreadPoolExecutor
from typing import Any
from unittest.mock import MagicMock, patch

import requests
from click.testing import CliRunner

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
from pyecodevices_rt2.const import PRODUCT_ENTRY, PRODUCT_VALUE, RESPONSE_ENTRY, RESPONSE_SUCCESS_VALUE
from pyecodevices_rt2.exceptions import EcoDevicesRT2ConnectError, EcoDevicesRT2RequestError


def _make_response(
    payload: Any,
    status_code: int = 200,
    url: str = "http://192.168.0.20:80/api/xdevices.json?key=secret",
) -> MagicMock:
    resp = MagicMock()
    resp.status_code = status_code
    resp.request = MagicMock(url=url)
    resp.json.return_value = payload
    resp.raise_for_status.return_value = None
    return resp


class TestEcoDevicesRT2Client(unittest.TestCase):
    """Tests for EcoDevicesRT2 core client, error handling, and caching."""

    def test_properties_and_context_manager(self) -> None:
        with EcoDevicesRT2("192.168.0.20", 8080, "mykey", timeout=5, cached_ms=1000) as rt2:
            self.assertEqual(rt2.host, "192.168.0.20")
            self.assertEqual(rt2.port, 8080)
            self.assertEqual(rt2.apikey, "mykey")
            self.assertEqual(rt2.cached_ms, 1000)
            self.assertEqual(rt2.apiurl, "http://192.168.0.20:8080/api/xdevices.json?key=mykey")

    def test_cache_is_isolated_between_instances(self) -> None:
        rt1 = EcoDevicesRT2("192.168.0.20", apikey="key1", cached_ms=5000)
        rt2 = EcoDevicesRT2("192.168.0.21", apikey="key2", cached_ms=5000)
        self.addCleanup(rt1.close)
        self.addCleanup(rt2.close)

        with (
            patch.object(
                rt1._session,
                "get",
                return_value=_make_response({PRODUCT_ENTRY: PRODUCT_VALUE, "R1": 1}),
            ) as mock_get1,
            patch.object(
                rt2._session,
                "get",
                return_value=_make_response({PRODUCT_ENTRY: PRODUCT_VALUE, "R1": 0}),
            ) as mock_get2,
        ):
            self.assertEqual(rt1.get("Get", "R", "R1"), 1)
            self.assertEqual(rt2.get("Get", "R", "R1"), 0)
            self.assertEqual(mock_get1.call_count, 1)
            self.assertEqual(mock_get2.call_count, 1)

    def test_cache_ttl_and_force_refresh_and_negative_cache(self) -> None:
        rt2 = EcoDevicesRT2("192.168.0.20", apikey="secret", cached_ms=1000)
        self.addCleanup(rt2.close)

        # Negative cached_ms on empty cache returns None (with command_entry) or {} without HTTP call
        with patch.object(rt2._session, "get") as mock_get:
            self.assertIsNone(rt2.get("Get", "R", "R1", cached_ms=-1))
            self.assertEqual(rt2.get("Get", "R", cached_ms=-1), {})
            mock_get.assert_not_called()

        with (
            patch(
                "pyecodevices_rt2.ecodevices_rt2.time.monotonic",
                side_effect=[10.0, 10.0, 10.5, 11.5, 11.5, 11.6, 11.6],
            ),
            patch.object(
                rt2._session,
                "get",
                side_effect=[
                    _make_response({PRODUCT_ENTRY: PRODUCT_VALUE, "R1": 1}),
                    _make_response({PRODUCT_ENTRY: PRODUCT_VALUE, "R1": 0}),
                    _make_response({PRODUCT_ENTRY: PRODUCT_VALUE, "R1": 1}),
                ],
            ) as mock_get,
        ):
            # 1st call populates cache (t=10.0s)
            self.assertEqual(rt2.get("Get=R", command_entry="R1"), 1)
            # 2nd call within 1000ms hits cache (t=10.5s)
            self.assertEqual(rt2.get("Get=R", command_entry="R1"), 1)
            # 3rd call after 1000ms refreshes (t=11.5s)
            self.assertEqual(rt2.get("Get=R", command_entry="R1"), 0)
            # 4th call with cached_ms=0 forces refresh (t=11.6s)
            self.assertEqual(rt2.get("Get=R", command_entry="R1", cached_ms=0), 1)
            self.assertEqual(mock_get.call_count, 3)

        # Negative cached_ms returns cached data when present
        with patch.object(rt2._session, "get") as mock_get:
            self.assertEqual(rt2.get("Get=R", command_entry="R1", cached_ms=-1), 1)
            mock_get.assert_not_called()

    def test_invalidate_cache_and_get_all_cached(self) -> None:
        rt2 = EcoDevicesRT2("192.168.0.20", apikey="secret", cached_ms=10000)
        self.addCleanup(rt2.close)

        with patch.object(
            rt2._session,
            "get",
            return_value=_make_response({PRODUCT_ENTRY: PRODUCT_VALUE, RESPONSE_ENTRY: RESPONSE_SUCCESS_VALUE}),
        ) as mock_get:
            cached = rt2.get_all_cached()
            self.assertEqual(mock_get.call_count, len(cached))
            for entry in cached.values():
                self.assertIn("last_call", entry)
                self.assertIn("response", entry)

        rt2.invalidate_cache("Get=R")
        self.assertEqual(rt2._cached["Get=R"], {})
        self.assertNotEqual(rt2._cached["Get=D"], {})

        rt2.invalidate_cache()
        for entry in rt2._cached.values():
            self.assertEqual(entry, {})

    def test_error_handling_and_apikey_masking(self) -> None:
        rt2 = EcoDevicesRT2("192.168.0.20", apikey="supersecretkey")
        self.addCleanup(rt2.close)

        # Connection error
        with patch.object(rt2._session, "get", side_effect=requests.Timeout("timed out")):
            with self.assertRaises(EcoDevicesRT2ConnectError):
                rt2.get("Index", "All")
            self.assertFalse(rt2.ping())

        # Invalid JSON
        bad_json_resp = _make_response({}, url="http://192.168.0.20:80/api/xdevices.json?key=supersecretkey&Index=All")
        bad_json_resp.json.side_effect = ValueError("No JSON")
        with patch.object(rt2._session, "get", return_value=bad_json_resp):
            with self.assertRaises(EcoDevicesRT2RequestError) as ctx:
                rt2.get("Index", "All")
            self.assertNotIn("supersecretkey", str(ctx.exception))
            self.assertIn("key=***", str(ctx.exception))
            self.assertFalse(rt2.ping())

        # Wrong product
        wrong_product_resp = _make_response(
            {PRODUCT_ENTRY: "Other"},
            url="http://192.168.0.20:80/api/xdevices.json?key=supersecretkey&Index=All",
        )
        with patch.object(rt2._session, "get", return_value=wrong_product_resp):
            with self.assertRaises(EcoDevicesRT2ConnectError) as ctx:
                rt2.get("Index", "All")
            self.assertNotIn("supersecretkey", str(ctx.exception))
            self.assertIn("key=***", str(ctx.exception))
            self.assertFalse(rt2.ping())

        # Missing entry
        with patch.object(rt2._session, "get", return_value=_make_response({PRODUCT_ENTRY: PRODUCT_VALUE})):
            with self.assertRaises(EcoDevicesRT2RequestError):
                rt2.get("Index", "All", "MissingKey")
            self.assertIsNone(rt2.get_entry("Index=All", "MissingKey"))

    def test_ping_success_and_int_command_value(self) -> None:
        rt2 = EcoDevicesRT2("192.168.0.20", apikey="secret")
        self.addCleanup(rt2.close)

        with patch.object(
            rt2._session,
            "get",
            return_value=_make_response({PRODUCT_ENTRY: PRODUCT_VALUE, RESPONSE_ENTRY: RESPONSE_SUCCESS_VALUE}),
        ) as mock_get:
            self.assertTrue(rt2.ping())
            self.assertEqual(rt2.get("SetR", 1, RESPONSE_ENTRY), RESPONSE_SUCCESS_VALUE)
            mock_get.assert_called_with(rt2.apiurl, params="SetR=1", timeout=10)

    def test_thread_safety_concurrent_cache_access(self) -> None:
        rt2 = EcoDevicesRT2("192.168.0.20", apikey="secret", cached_ms=5000)
        self.addCleanup(rt2.close)

        with patch.object(
            rt2._session,
            "get",
            return_value=_make_response({PRODUCT_ENTRY: PRODUCT_VALUE, "R1": 1}),
        ):
            with ThreadPoolExecutor(max_workers=8) as pool:
                results = list(pool.map(lambda _: rt2.get("Get=R", command_entry="R1"), range(20)))
            self.assertEqual(results, [1] * 20)


class TestDeviceClasses(unittest.TestCase):
    """Tests for all EcoDevices RT2 device classes."""

    def setUp(self) -> None:
        self.rt2 = EcoDevicesRT2("192.168.0.20", apikey="secret", cached_ms=10000)
        self.addCleanup(self.rt2.close)

    def test_counter_and_deprecated_substrat(self) -> None:
        counter = Counter(self.rt2, 1)
        with patch.object(
            self.rt2._session,
            "get",
            side_effect=[
                _make_response({PRODUCT_ENTRY: PRODUCT_VALUE, "Index_C1": 42}),
                _make_response({PRODUCT_ENTRY: PRODUCT_VALUE, "Price_C1": 12.5}),
                _make_response({PRODUCT_ENTRY: PRODUCT_VALUE, RESPONSE_ENTRY: RESPONSE_SUCCESS_VALUE}),
                _make_response({PRODUCT_ENTRY: PRODUCT_VALUE, RESPONSE_ENTRY: RESPONSE_SUCCESS_VALUE}),
                _make_response({PRODUCT_ENTRY: PRODUCT_VALUE, RESPONSE_ENTRY: RESPONSE_SUCCESS_VALUE}),
                _make_response({PRODUCT_ENTRY: PRODUCT_VALUE, RESPONSE_ENTRY: RESPONSE_SUCCESS_VALUE}),
            ],
        ) as mock_get:
            self.assertEqual(counter.value, 42)
            self.assertEqual(counter.price, 12.5)
            # Cached hit
            self.assertEqual(counter.value, 42)
            self.assertTrue(counter.add(5))
            # Cache must be invalidated after write
            self.assertEqual(self.rt2._cached["Index=All"], {})
            self.assertTrue(counter.subtract(3))
            with self.assertWarns(DeprecationWarning):
                self.assertTrue(counter.substrat(2))
            counter.value = 100
            self.assertEqual(mock_get.call_args_list[-1].kwargs["params"], "SetC01=100")

    def test_digital_input(self) -> None:
        di1 = DigitalInput(self.rt2, 1)
        di2 = DigitalInput(self.rt2, 2)
        di3 = DigitalInput(self.rt2, 3)
        with patch.object(
            self.rt2._session,
            "get",
            return_value=_make_response({PRODUCT_ENTRY: PRODUCT_VALUE, "D1": 1, "D2": 0}),
        ):
            self.assertTrue(di1.status)
            self.assertFalse(di2.status)
            self.assertIsNone(di3.status)

    def test_switches_relay_virtualoutput_enocean(self) -> None:
        for cls, link, entry, set_on, set_off, set_toggle in [
            (Relay, "Get=R", "R1", "SetR=01", "ClearR=01", "ToggleR=01"),
            (VirtualOutput, "Get=VO", "VO1", "SetVO=001", "ClearVO=001", "ToggleVO=001"),
            (EnOceanSwitch, "Get=XENO", "ENO ACTIONNEUR1", "SetEnoPC=1", "ClearEnoPC=1", "ToggleEnoPC=1"),
        ]:
            dev = cls(self.rt2, 1)
            with patch.object(
                self.rt2._session,
                "get",
                side_effect=[
                    _make_response({PRODUCT_ENTRY: PRODUCT_VALUE, entry: 1}),
                    _make_response({PRODUCT_ENTRY: PRODUCT_VALUE, RESPONSE_ENTRY: RESPONSE_SUCCESS_VALUE}),
                    _make_response({PRODUCT_ENTRY: PRODUCT_VALUE, RESPONSE_ENTRY: RESPONSE_SUCCESS_VALUE}),
                    _make_response({PRODUCT_ENTRY: PRODUCT_VALUE, RESPONSE_ENTRY: RESPONSE_SUCCESS_VALUE}),
                    _make_response({PRODUCT_ENTRY: PRODUCT_VALUE, RESPONSE_ENTRY: RESPONSE_SUCCESS_VALUE}),
                ],
            ) as mock_get:
                self.assertTrue(dev.status)
                self.assertIn("last_call", self.rt2._cached[link])
                self.assertTrue(dev.off())
                self.assertEqual(self.rt2._cached[link], {})
                self.assertTrue(dev.on())
                self.assertTrue(dev.toggle())
                dev.status = True
                params = [call.kwargs["params"] for call in mock_get.call_args_list]
                self.assertEqual(params, [link, set_off, set_on, set_toggle, set_on])

    def test_sensors_enocean_supplierindex_toroid_xthl_post(self) -> None:
        with patch.object(
            self.rt2._session,
            "get",
            side_effect=[
                _make_response({PRODUCT_ENTRY: PRODUCT_VALUE, "ENO ANALOG1": 21.5}),
                _make_response({PRODUCT_ENTRY: PRODUCT_VALUE, "Index_TI1": 1000, "Index_TORE1": 500}),
                _make_response({PRODUCT_ENTRY: PRODUCT_VALUE, "Price_TI1": 150.0}),
                _make_response({PRODUCT_ENTRY: PRODUCT_VALUE, "Price_TORE1": 75.5}),
                _make_response({PRODUCT_ENTRY: PRODUCT_VALUE, "THL1-TEMP": 20.1, "THL1-HUM": 55.0, "THL1-LUM": 300}),
                _make_response({PRODUCT_ENTRY: PRODUCT_VALUE, "INSTANT_POSTE1": 450, "P1_SSP2": 120}),
                _make_response({PRODUCT_ENTRY: PRODUCT_VALUE, "INDEX_POSTE1": 1000}),
                _make_response({PRODUCT_ENTRY: PRODUCT_VALUE, "DAY_INDEX_POSTE1": 10}),
                _make_response({PRODUCT_ENTRY: PRODUCT_VALUE, "PRICE_POSTE1": 200.0}),
                _make_response({PRODUCT_ENTRY: PRODUCT_VALUE, "DAY_PRICE_POSTE1": 2.0}),
            ],
        ):
            self.assertEqual(EnOceanSensor(self.rt2, 1).value, 21.5)
            si = SupplierIndex(self.rt2, 1)
            self.assertEqual(si.value, 1000)
            self.assertEqual(si.price, 150.0)
            toroid = Toroid(self.rt2, 1)
            self.assertEqual(toroid.value, 500)
            self.assertEqual(toroid.price, 75.5)
            xthl = XTHL(self.rt2, 1)
            self.assertEqual(xthl.temperature, 20.1)
            self.assertEqual(xthl.humidity, 55.0)
            self.assertEqual(xthl.luminosity, 300)
            post = Post(self.rt2, 1)
            self.assertEqual(post.instant, 450)
            self.assertEqual(post.index, 1000)
            self.assertEqual(post.index_day, 10)
            self.assertEqual(post.price, 200.0)
            self.assertEqual(post.price_day, 2.0)
            subpost = Post(self.rt2, 1, 2)
            self.assertEqual(subpost.instant, 120)

    def test_x4fp(self) -> None:
        with self.assertRaises(ValueError):
            X4FP(self.rt2, 0, 1)
        with self.assertRaises(ValueError):
            X4FP(self.rt2, 1, 5)

        fp = X4FP(self.rt2, 2, 3)  # _fp_value = (2-1)*4 + 3 = 7 -> SetFP07=%d
        with patch.object(
            self.rt2._session,
            "get",
            side_effect=[
                _make_response({PRODUCT_ENTRY: PRODUCT_VALUE, "FP2 Zone 3": "Confort"}),
                _make_response({PRODUCT_ENTRY: PRODUCT_VALUE, RESPONSE_ENTRY: RESPONSE_SUCCESS_VALUE}),
                _make_response({PRODUCT_ENTRY: PRODUCT_VALUE, "FP2 Zone 3": "Eco"}),
                _make_response({PRODUCT_ENTRY: PRODUCT_VALUE, "FP2 Zone 3": 0}),
                _make_response({PRODUCT_ENTRY: PRODUCT_VALUE, "FP2 Zone 3": "UnexpectedMode"}),
            ],
        ) as mock_get:
            self.assertEqual(fp.mode, 0)
            self.assertIn("last_call", self.rt2._cached["Get=FP"])

            # Setting mode invalidates Get=FP cache without sleeping or re-reading immediately
            fp.mode = 1
            self.assertEqual(self.rt2._cached["Get=FP"], {})
            self.assertEqual(mock_get.call_args_list[1].kwargs["params"], "SetFP07=1")

            self.assertEqual(fp.get_mode(cached_ms=0), 1)
            self.assertEqual(fp.get_mode(cached_ms=0), -1)
            with self.assertRaises(EcoDevicesRT2RequestError):
                fp.get_mode(cached_ms=0)

        # Invalid mode values must raise before sending any HTTP request
        with patch.object(self.rt2._session, "get") as mock_get:
            for invalid in (-1, 6, True, "Eco"):
                with self.assertRaises(EcoDevicesRT2RequestError):
                    fp.mode = invalid  # type: ignore[assignment]
            mock_get.assert_not_called()

        # Non-success response raises EcoDevicesRT2RequestError
        with (
            patch.object(
                self.rt2._session,
                "get",
                return_value=_make_response({PRODUCT_ENTRY: PRODUCT_VALUE, RESPONSE_ENTRY: "Error"}),
            ),
            self.assertRaises(EcoDevicesRT2RequestError),
        ):
            fp.mode = 3

    def test_cli(self) -> None:
        runner = CliRunner()
        result = runner.invoke(cli.main)
        self.assertEqual(result.exit_code, 0)
        self.assertIn("pyecodevices_rt2.cli.main", result.output)


if __name__ == "__main__":
    unittest.main()
