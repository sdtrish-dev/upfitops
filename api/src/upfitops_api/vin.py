"""VIN decoding through NHTSA's free vPIC API (no key needed), with a small cache."""

import threading
from collections import OrderedDict
from functools import lru_cache
from typing import Any

import httpx

from upfitops_api.errors import ApiError, ErrorCode
from upfitops_api.schemas import VinDecode

NHTSA_URL = "https://vpic.nhtsa.dot.gov/api/vehicles/"
# vPIC can be slow. Better to say "type it in yourself" than leave the form hanging.
TIMEOUT_SECONDS = 5.0
CACHE_SIZE = 500


def _make_name(make: str) -> str:
    # vPIC returns makes in capitals. "TOYOTA" reads better as "Toyota", but
    # short ones are acronyms (GMC, RAM, BMW) and stay as they are.
    return make if len(make) <= 3 else make.title()


def _parse(vin: str, payload: dict[str, Any]) -> VinDecode | None:
    results = payload.get("Results") or [{}]
    row: dict[str, Any] = results[0]

    def field(name: str) -> str | None:
        value = str(row.get(name) or "").strip()
        return value or None

    make, model = field("Make"), field("Model")
    if not make or not model:
        return None
    year = field("ModelYear")
    trim = field("Trim")
    title = " ".join(part for part in (year, _make_name(make), model, trim) if part)
    return VinDecode(
        vin=vin,
        year=int(year) if year and year.isdigit() else None,
        make=_make_name(make),
        model=model,
        trim=trim,
        body_class=field("BodyClass"),
        vehicle_title=title[:120],
    )


class VinDecoder:
    def __init__(self, client: httpx.Client) -> None:
        self._client = client
        self._cache: OrderedDict[str, VinDecode] = OrderedDict()
        self._lock = threading.Lock()

    def decode(self, vin: str) -> VinDecode:
        with self._lock:
            if vin in self._cache:
                self._cache.move_to_end(vin)
                return self._cache[vin]

        try:
            response = self._client.get(
                f"DecodeVinValues/{vin}", params={"format": "json"}, timeout=TIMEOUT_SECONDS
            )
            response.raise_for_status()
            decoded = _parse(vin, response.json())
        except (httpx.HTTPError, ValueError) as error:
            raise ApiError(
                503,
                ErrorCode.VIN_LOOKUP_FAILED,
                "The VIN lookup service isn't answering. Type the vehicle in yourself.",
                "vin",
            ) from error

        if decoded is None:
            raise ApiError(
                404,
                ErrorCode.VIN_NOT_DECODED,
                "Couldn't find a vehicle for that VIN. Check it, or type the vehicle in yourself.",
                "vin",
            )

        # Only successes are cached: a timeout today might work in a minute.
        with self._lock:
            self._cache[vin] = decoded
            if len(self._cache) > CACHE_SIZE:
                self._cache.popitem(last=False)
        return decoded


@lru_cache
def get_vin_decoder() -> VinDecoder:
    """FastAPI dependency. One shared client keeps connections to NHTSA open."""
    return VinDecoder(httpx.Client(base_url=NHTSA_URL, headers={"User-Agent": "UpfitOps demo app"}))
