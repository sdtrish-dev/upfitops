from typing import Annotated

from fastapi import APIRouter, Depends

from upfitops_api.auth import ManagerRole
from upfitops_api.errors import ApiError, ErrorCode, error_responses
from upfitops_api.ratelimit import vin_limit
from upfitops_api.schemas import VinDecode, normalize_vin
from upfitops_api.vin import VinDecoder, get_vin_decoder

router = APIRouter(prefix="/api/vin", tags=["vin"])


@router.get(
    "/{vin}",
    summary="Decode a VIN into year, make and model",
    response_model=VinDecode,
    responses=error_responses(401, 403, 404, 422, 429, 503),
    dependencies=[Depends(vin_limit)],
)
def decode_vin(
    vin: str, decoder: Annotated[VinDecoder, Depends(get_vin_decoder)], _: ManagerRole
) -> VinDecode:
    """Looks the VIN up with NHTSA vPIC and caches the answer. Managers only,
    since only they create builds (and it keeps anonymous traffic off NHTSA).

    Errors: `validation_error` (422, bad format), `vin_not_decoded` (404),
    `rate_limited` (429), `vin_lookup_failed` (503, NHTSA slow or down: let
    the user type it in).
    """
    # Checked before anything is sent to NHTSA, with the same rule as the order form.
    try:
        clean = normalize_vin(vin)
    except ValueError as error:
        raise ApiError(422, ErrorCode.VALIDATION_ERROR, str(error), "vin") from error
    return decoder.decode(clean)
