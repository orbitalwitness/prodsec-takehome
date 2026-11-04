from __future__ import annotations

from quilllane.web.deps import bearer_token


def test_reads_the_token_whatever_the_scheme_case() -> None:
    assert bearer_token("Bearer abc") == "abc"
    assert bearer_token("bearer abc") == "abc"


def test_rejects_other_schemes_and_empty_tokens() -> None:
    assert bearer_token("Basic abc") is None
    assert bearer_token("Bearer ") is None
    assert bearer_token("") is None
