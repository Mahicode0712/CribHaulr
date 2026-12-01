import pytest

from backend.services.vibe_score import calculate_vibe_score


def test_empty_box_score_is_zero() -> None:
    assert calculate_vibe_score([], [], total_paise=0, budget_paise=100_000) == 0


def test_over_budget_penalty_is_five_per_full_ten_percent_and_capped() -> None:
    assert calculate_vibe_score(
        [1.0], ["Desk"], total_paise=110_000, budget_paise=100_000
    ) == 77
    assert calculate_vibe_score(
        [1.0], ["Desk"], total_paise=200_000, budget_paise=100_000
    ) == 57


def test_perfect_vibe_match_gets_full_score() -> None:
    assert calculate_vibe_score(
        [1.0, 1.0, 1.0, 1.0, 1.0],
        ["Desk", "Decor", "Comfort", "Utility", "Fun"],
        total_paise=100_000,
        budget_paise=100_000,
    ) == 100


@pytest.mark.parametrize(
    ("weights", "categories", "total", "budget"),
    [
        ([0.5], [], 0, 100),
        ([], [], -1, 100),
        ([], [], 0, 0),
        ([1.1], ["Desk"], 0, 100),
    ],
)
def test_invalid_score_inputs_are_rejected(
    weights: list[float], categories: list[str], total: int, budget: int
) -> None:
    with pytest.raises(ValueError):
        calculate_vibe_score(weights, categories, total, budget)
