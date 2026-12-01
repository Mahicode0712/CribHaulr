from collections.abc import Iterable


def calculate_vibe_score(
    weights: Iterable[float],
    categories: Iterable[str],
    total_paise: int,
    budget_paise: int,
) -> int:
    """Score selected products against a vibe and budget, returning 0–100."""
    item_weights = tuple(weights)
    item_categories = tuple(categories)
    if budget_paise <= 0:
        raise ValueError("budget_paise must be greater than zero")
    if total_paise < 0:
        raise ValueError("total_paise cannot be negative")
    if len(item_weights) != len(item_categories):
        raise ValueError("weights and categories must have the same length")
    if any(not 0 <= weight <= 1 for weight in item_weights):
        raise ValueError("weights must be between zero and one")

    match_points = 80 * (sum(item_weights) / len(item_weights)) if item_weights else 0
    category_points = min(len(set(item_categories)), 5) * 2
    completeness_points = 10 if 4 <= len(item_weights) <= 5 else 0
    over_budget_ratio = max(total_paise - budget_paise, 0) / budget_paise
    budget_penalty = min(int(over_budget_ratio * 10) * 5, 25)

    return round(
        min(
            max(
                match_points + category_points + completeness_points - budget_penalty,
                0,
            ),
            100,
        )
    )
