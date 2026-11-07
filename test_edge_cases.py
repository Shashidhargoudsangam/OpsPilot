import pytest

from app.log_tools import search_logs


def test_empty_keyword():

    with pytest.raises(
        ValueError,
        match="Search keyword cannot be empty"
    ):
        search_logs("")


def test_whitespace_keyword():

    with pytest.raises(
        ValueError,
        match="Search keyword cannot be empty"
    ):
        search_logs("   ")


def test_keyword_with_no_matches():

    results = search_logs(
        "NONEXISTENT_ERROR_12345"
    )

    assert results == []
    assert len(results) == 0