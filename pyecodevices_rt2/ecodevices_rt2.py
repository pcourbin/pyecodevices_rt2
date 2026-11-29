"""Client for the GCE Ecodevices RT2 HTTP/JSON API."""

from __future__ import annotations

import copy
import threading
import time
from typing import Any, Self

import requests

from .const import (
    INDEX_GET_LINK,
    PRODUCT_ENTRY,
    PRODUCT_VALUE,
    RESPONSE_ENTRY,
    RESPONSE_SUCCESS_VALUE,
    RT2_API_GET_LINK_CACHED,
)
from .exceptions import EcoDevicesRT2ConnectError, EcoDevicesRT2RequestError


class EcoDevicesRT2:
    """Class representing the Ecodevices RT2 and its API."""

    def __init__(
        self,
        host: str,
        port: int = 80,
        apikey: str = "",
        timeout: int = 10,
        cached_ms: int = 0,
    ) -> None:
        self._host = host
        self._port = port
        self._apikey = apikey
        self._apiurl = f"http://{host}:{port}/api/xdevices.json?key={apikey}"
        self._timeout = timeout
        self._cached_ms = cached_ms
        self._cached: dict[str, dict[str, Any]] = copy.deepcopy(RT2_API_GET_LINK_CACHED)
        self._session = requests.Session()
        self._lock = threading.RLock()

    def __enter__(self) -> Self:
        return self

    def __exit__(self, *args: object) -> None:
        self.close()

    def close(self) -> None:
        """Close the underlying HTTP session."""
        self._session.close()

    @property
    def host(self) -> str:
        """Return the hostname."""
        return self._host

    @property
    def port(self) -> int:
        """Return the port."""
        return self._port

    @property
    def apikey(self) -> str:
        """Return the apikey."""
        return self._apikey

    @property
    def apiurl(self) -> str:
        """Return the default apiurl."""
        return self._apiurl

    @property
    def cached_ms(self) -> int:
        """Return the maximum cached value in milliseconds."""
        return self._cached_ms

    def _sanitize_url(self, url: str | None) -> str:
        """Mask the API key in URLs before including them in error messages."""
        if not url:
            return ""
        if self._apikey:
            return url.replace(f"key={self._apikey}", "key=***")
        return url

    def _request(self, params: str) -> dict[str, Any]:
        """Execute an API GET request and validate the RT2 JSON payload."""
        try:
            r = self._session.get(self._apiurl, params=params, timeout=self._timeout)
            r.raise_for_status()
        except requests.RequestException as err:
            raise EcoDevicesRT2ConnectError(
                f"Ecodevices RT2 connection error on command '{params}': {err}"
            ) from err

        try:
            content = r.json()
        except ValueError as err:
            raise EcoDevicesRT2RequestError(
                f"Ecodevices RT2 API invalid JSON response\nUrl: {self._sanitize_url(r.request.url)}"
            ) from err

        if not isinstance(content, dict):
            raise EcoDevicesRT2RequestError(
                f"Ecodevices RT2 API unexpected payload type\nUrl: {self._sanitize_url(r.request.url)}"
            )

        product = content.get(PRODUCT_ENTRY)
        if product == PRODUCT_VALUE:
            return content

        raise EcoDevicesRT2ConnectError(
            f"Ecodevices RT2 API wrong 'product' name\n"
            f"Url: {self._sanitize_url(r.request.url)} \nValues: {content}"
        )

    def ping(self) -> bool:
        """Return True if the Ecodevices RT2 responds with a success status."""
        try:
            return self.get(INDEX_GET_LINK, command_entry=RESPONSE_ENTRY) == RESPONSE_SUCCESS_VALUE
        except (requests.RequestException, EcoDevicesRT2ConnectError, EcoDevicesRT2RequestError, ValueError):
            return False

    def invalidate_cache(self, command: str | None = None) -> None:
        """Invalidate one cached command, or the entire cache if command is None."""
        with self._lock:
            if command is None:
                for key in self._cached:
                    self._cached[key] = {}
            elif command in self._cached:
                self._cached[command] = {}

    def get_all_cached(self) -> dict[str, dict[str, Any]]:
        """Refresh and return all cacheable API endpoints."""
        with self._lock:
            for complete_command in list(self._cached):
                self.get(complete_command, cached_ms=0)
            return self._cached

    def get(
        self,
        command: str,
        command_value: str | int | None = None,
        command_entry: str | None = None,
        cached_ms: int | None = None,
    ) -> Any:
        """Get value from API: http://{host}:{port}/api/xdevices.json?key={apikey}&{command}={command_value},
        then optionally extract {command_entry} from the JSON response.
        """
        complete_command = f"{command}={command_value}" if command_value is not None else command
        effective_cached_ms = self._cached_ms if cached_ms is None else cached_ms

        response: dict[str, Any] | None = None
        with self._lock:
            now_ms = time.monotonic() * 1000
            cached_entry = self._cached.get(complete_command)
            if cached_entry and "last_call" in cached_entry and "response" in cached_entry:
                last_call_ms = cached_entry["last_call"]
                if effective_cached_ms < 0 or (now_ms - last_call_ms) <= effective_cached_ms:
                    response = cached_entry["response"]

            if response is None and effective_cached_ms < 0:
                return None if command_entry is not None else {}

            if response is None:
                response = self._request(complete_command)
                if complete_command in self._cached:
                    self._cached[complete_command] = {
                        "last_call": time.monotonic() * 1000,
                        "response": response,
                    }

        if command_entry is not None:
            if command_entry in response:
                return response[command_entry]
            raise EcoDevicesRT2RequestError(
                f"Ecodevices RT2 API error, key '{command_entry}' not in return from command: "
                f"{complete_command} \nValues: {response}"
            )
        return response

    def get_entry(self, command: str, entry: str, cached_ms: int | None = None) -> Any:
        """Fetch command (with optional cache) and return entry if present, else None."""
        response = self.get(command, cached_ms=cached_ms)
        if isinstance(response, dict) and entry in response:
            return response[entry]
        return None
