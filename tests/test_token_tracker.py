import pytest

from core.token_tracker import TokenBudgetExceeded, TokenTracker, estimate_tokens


def test_estimate_tokens_non_empty():
    assert estimate_tokens("hello world") >= 1
    assert estimate_tokens("") == 0


def test_tracker_add_and_remaining(tmp_path):
    tracker = TokenTracker(budget=100, usage_file=str(tmp_path / "usage.json"))
    assert tracker.remaining == 100
    tracker.add(10, 20)
    assert tracker.used == 30
    assert tracker.remaining == 70
    assert tracker.percent_used == pytest.approx(30.0)


def test_tracker_persists(tmp_path):
    f = str(tmp_path / "usage.json")
    TokenTracker(budget=1000, usage_file=f).add(5, 5)
    assert TokenTracker(budget=1000, usage_file=f).used == 10


def test_tracker_blocks_over_budget(tmp_path):
    tracker = TokenTracker(budget=10, usage_file=str(tmp_path / "u.json"))
    with pytest.raises(TokenBudgetExceeded):
        tracker.check_or_raise(11)
    tracker.check_or_raise(10)  # exactly at budget is allowed


def test_tracker_reset(tmp_path):
    tracker = TokenTracker(budget=100, usage_file=str(tmp_path / "u.json"))
    tracker.add(50, 50)
    tracker.reset()
    assert tracker.used == 0
