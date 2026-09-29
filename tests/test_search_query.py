from app.domain.search_query import SearchQuery


def test_search_query_defaults_all_none() -> None:
    query = SearchQuery()
    assert query.keyword is None
    assert query.location is None
    assert query.start is None
    assert query.end is None
