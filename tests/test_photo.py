from datetime import datetime
from uuid import uuid4

import pytest
from pydantic import ValidationError

from app.domain.photo import Photo


def test_photo_defaults_optional_fields() -> None:
    photo = Photo(id=uuid4(), r2_key="photos/2024/08/abc.jpg", filename="IMG_1234.jpg")
    assert photo.location is None
    assert photo.geo is None
    assert photo.location_source is None
    assert photo.tags == []
    assert photo.caption == ""
    assert photo.favorite is False
    assert photo.created_at is not None
    assert photo.updated_at is not None
    assert photo.source_format is None
    assert photo.thumb_key is None
    assert photo.webp_key is None
    assert photo.jpeg_key is None
    assert photo.processing_status == "ready"
    assert photo.processing_error is None


def test_photo_is_frozen() -> None:
    photo = Photo(id=uuid4(), r2_key="k", filename="f.jpg")
    with pytest.raises(ValidationError):
        photo.caption = "x"


def test_photo_rejects_missing_required() -> None:
    with pytest.raises(ValidationError):
        Photo(r2_key="k", filename="f.jpg")  # type: ignore[call-arg]


def test_photo_rejects_naive_created_at() -> None:
    with pytest.raises(ValidationError):
        Photo(
            id=uuid4(),
            r2_key="k",
            filename="f.jpg",
            created_at=datetime(2024, 8, 1),
        )
