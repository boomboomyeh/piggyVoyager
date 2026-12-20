import pytest
from pydantic import ValidationError

from app.domain.geo import GeoPoint


def test_geopoint_accepts_valid_bounds() -> None:
    assert GeoPoint(latitude=-90, longitude=180).latitude == -90
    assert GeoPoint(latitude=90, longitude=-180).longitude == -180


@pytest.mark.parametrize(
    ("latitude", "longitude"),
    [(-90.1, 0), (90.1, 0), (0, -180.1), (0, 180.1)],
)
def test_geopoint_rejects_out_of_range(latitude: float, longitude: float) -> None:
    with pytest.raises(ValidationError):
        GeoPoint(latitude=latitude, longitude=longitude)


def test_geopoint_rejects_non_finite_values() -> None:
    with pytest.raises(ValidationError):
        GeoPoint(latitude=float("nan"), longitude=0)
