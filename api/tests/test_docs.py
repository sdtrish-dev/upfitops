from fastapi.testclient import TestClient

from upfitops_api.main import app


def test_docs_page_loads() -> None:
    assert TestClient(app).get("/docs").status_code == 200


def test_operation_ids_are_clean_function_names() -> None:
    # These become function names in the front end's generated client.
    spec = TestClient(app).get("/openapi.json").json()
    ids = {op["operationId"] for ops in spec["paths"].values() for op in ops.values()}

    assert ids == {
        "health",
        "read_board",
        "read_metrics",
        "create_build_order",
        "update_build_order",
        "transition_build_order",
        "list_build_order_events",
        "decode_vin",
        "demo_login",
    }


def test_every_error_response_uses_the_error_shape() -> None:
    spec = TestClient(app).get("/openapi.json").json()
    for ops in spec["paths"].values():
        for op in ops.values():
            for status, response in op["responses"].items():
                if status.startswith(("4", "5")):
                    schema = response["content"]["application/json"]["schema"]
                    assert schema == {"$ref": "#/components/schemas/ErrorBody"}
