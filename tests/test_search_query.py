from datetime import UTC, datetime

import pytest
from pydantic import ValidationError

from app.domain.search_query import SearchQuery


def test_search_query_defaults_all_none() -> None:
    query = SearchQuery()
    assert query.keyword is None
    assert query.location is None
    assert query.start is None
    assert query.end is None
    assert query.favorite is None


def test_search_query_rejects_naive_datetime() -> None:
    with pytest.raises(ValidationError):
        SearchQuery(start=datetime(2024, 8, 1))


def test_search_query_accepts_timezone_aware_datetime() -> None:
    start = datetime(2024, 8, 1, tzinfo=UTC)
    query = SearchQuery(start=start)
    assert query.start == start
