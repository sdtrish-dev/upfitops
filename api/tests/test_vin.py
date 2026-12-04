from collections.abc import Callable, Iterator

import httpx
import pytest
from fastapi.testclient import TestClient

from upfitops_api.auth import issue_token
from upfitops_api.enums import Role
from upfitops_api.main import app
from upfitops_api.vin import NHTSA_URL, VinDecoder, get_vin_decoder

VIN = "1FTFW1E50PFA00001"  # made-up, shaped like a Ford truck VIN

DECODED = {
    "Results": [
        {
            "ModelYear": "2023",
            "Make": "FORD",
            "Model": "F-150",
            "Trim": "Lariat",
            "BodyClass": "Pickup",
            "ErrorCode": "0",
        }
    ]
}

Handler = Callable[[httpx.Request], httpx.Response]


@pytest.fixture
def nhtsa() -> Iterator[Callable[[Handler], TestClient]]:
    """Swaps NHTSA for a fake that answers with whatever the test hands it."""
    calls: list[httpx.Request] = []

    def use(handler: Handler) -> TestClient:
        def record(request: httpx.Request) -> httpx.Response:
            calls.append(request)
            return handler(request)

        transport = httpx.MockTransport(record)
        decoder = VinDecoder(httpx.Client(base_url=NHTSA_URL, transport=transport))
        app.dependency_overrides[get_vin_decoder] = lambda: decoder
        client = TestClient(app)
        client.headers["Authorization"] = f"Bearer {issue_token(Role.MANAGER).access_token}"
        client.calls = calls  # type: ignore[attr-defined]
        return client

    yield use
    app.dependency_overrides.clear()


def test_decodes_and_builds_a_title(nhtsa: Callable[[Handler], TestClient]) -> None:
    client = nhtsa(lambda request: httpx.Response(200, json=DECODED))

    response = client.get(f"/api/vin/{VIN.lower()}")

    assert response.status_code == 200
    assert response.json() == {
        "vin": VIN,
        "year": 2023,
        "make": "Ford",
        "model": "F-150",
        "trim": "Lariat",
        "body_class": "Pickup",
        "vehicle_title": "2023 Ford F-150 Lariat",
    }
    assert client.calls[0].url.path.endswith(f"/DecodeVinValues/{VIN}")  # type: ignore[attr-defined]


def test_short_makes_stay_in_capitals(nhtsa: Callable[[Handler], TestClient]) -> None:
    payload = {"Results": [{"ModelYear": "2022", "Make": "RAM", "Model": "2500", "Trim": ""}]}
    client = nhtsa(lambda request: httpx.Response(200, json=payload))

    assert client.get(f"/api/vin/{VIN}").json()["vehicle_title"] == "2022 RAM 2500"


def test_successful_lookups_are_cached(nhtsa: Callable[[Handler], TestClient]) -> None:
    client = nhtsa(lambda request: httpx.Response(200, json=DECODED))

    client.get(f"/api/vin/{VIN}")
    client.get(f"/api/vin/{VIN}")

    assert len(client.calls) == 1  # type: ignore[attr-defined]


@pytest.mark.parametrize(
    "vin",
    ["1FTFW1E50PFA0000", "1FTFW1E50PFA0000I", "1FTFW1E50PFA0000-"],
    ids=["16-chars", "has-I", "has-dash"],
)
def test_bad_format_never_reaches_nhtsa(nhtsa: Callable[[Handler], TestClient], vin: str) -> None:
    client = nhtsa(lambda request: httpx.Response(200, json=DECODED))

    response = client.get(f"/api/vin/{vin}")

    assert response.status_code == 422
    assert response.json()["field"] == "vin"
    assert client.calls == []  # type: ignore[attr-defined]


def test_unknown_vehicle(nhtsa: Callable[[Handler], TestClient]) -> None:
    empty = {"Results": [{"Make": "", "Model": "", "ErrorCode": "7", "ErrorText": "Bad VIN"}]}
    client = nhtsa(lambda request: httpx.Response(200, json=empty))

    response = client.get(f"/api/vin/{VIN}")

    assert response.status_code == 404
    assert response.json()["code"] == "vin_not_decoded"


@pytest.mark.parametrize(
    "handler",
    [
        lambda request: httpx.Response(502),
        lambda request: httpx.Response(200, text="<html>maintenance</html>"),
        lambda request: (_ for _ in ()).throw(httpx.ReadTimeout("slow", request=request)),
    ],
    ids=["server-error", "not-json", "timeout"],
)
def test_lookup_failures_say_type_it_in(
    nhtsa: Callable[[Handler], TestClient], handler: Handler
) -> None:
    client = nhtsa(handler)

    response = client.get(f"/api/vin/{VIN}")

    assert response.status_code == 503
    assert response.json()["code"] == "vin_lookup_failed"
    # A failure isn't cached: the next try asks NHTSA again.
    client.get(f"/api/vin/{VIN}")
    assert len(client.calls) == 2  # type: ignore[attr-defined]
