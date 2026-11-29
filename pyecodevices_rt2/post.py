"""Post and Sub-Post device class for GCE Ecodevices RT2."""

from __future__ import annotations

from .const import RT2_API
from .ecodevices_rt2 import EcoDevicesRT2


class Post:
    """Class representing the Post or Sub-Post."""

    def __init__(self, ecort2: EcoDevicesRT2, id_post: int, id_subpost: int | None = None) -> None:
        self._ecort2 = ecort2
        self._id_post = id_post
        self._id_subpost = id_subpost
        if id_subpost is not None:
            self._type = "subpost"
            subpost_arg: int | str = id_subpost
        else:
            self._type = "post"
            subpost_arg = ""

        api_cfg = RT2_API[self._type]
        self._instant_get_link = api_cfg["instant"]["get"]["link"]
        self._instant_get_entry = api_cfg["instant"]["get"]["entry"] % (self._id_post, subpost_arg)
        self._index_get_link = api_cfg["index"]["get"]["link"]
        self._index_get_entry = api_cfg["index"]["get"]["entry"] % (self._id_post, subpost_arg)
        self._index_day_get_link = api_cfg["index_day"]["get"]["link"]
        self._index_day_get_entry = api_cfg["index_day"]["get"]["entry"] % (self._id_post, subpost_arg)
        self._price_get_link = api_cfg["price"]["get"]["link"]
        self._price_get_entry = api_cfg["price"]["get"]["entry"] % (self._id_post, subpost_arg)
        self._price_day_get_link = api_cfg["price_day"]["get"]["link"]
        self._price_day_get_entry = api_cfg["price_day"]["get"]["entry"] % (self._id_post, subpost_arg)

    def get_instant(self, cached_ms: int | None = None) -> float | None:
        """Return the instant power of post/subpost."""
        value: float | None = self._ecort2.get_entry(
            self._instant_get_link, self._instant_get_entry, cached_ms=cached_ms
        )
        return value

    @property
    def instant(self) -> float | None:
        """Return the instant power of post/subpost."""
        return self.get_instant()

    def get_index(self, cached_ms: int | None = None) -> float | None:
        """Return the index of post/subpost."""
        value: float | None = self._ecort2.get_entry(
            self._index_get_link, self._index_get_entry, cached_ms=cached_ms
        )
        return value

    @property
    def index(self) -> float | None:
        """Return the index of post/subpost."""
        return self.get_index()

    def get_index_day(self, cached_ms: int | None = None) -> float | None:
        """Return the index of the current day of post/subpost."""
        value: float | None = self._ecort2.get_entry(
            self._index_day_get_link, self._index_day_get_entry, cached_ms=cached_ms
        )
        return value

    @property
    def index_day(self) -> float | None:
        """Return the index of the current day of post/subpost."""
        return self.get_index_day()

    def get_price(self, cached_ms: int | None = None) -> float | None:
        """Return the price of post/subpost."""
        value: float | None = self._ecort2.get_entry(
            self._price_get_link, self._price_get_entry, cached_ms=cached_ms
        )
        return value

    @property
    def price(self) -> float | None:
        """Return the price of post/subpost."""
        return self.get_price()

    def get_price_day(self, cached_ms: int | None = None) -> float | None:
        """Return the price of the current day of post/subpost."""
        value: float | None = self._ecort2.get_entry(
            self._price_day_get_link, self._price_day_get_entry, cached_ms=cached_ms
        )
        return value

    @property
    def price_day(self) -> float | None:
        """Return the price of the current day of post/subpost."""
        return self.get_price_day()
