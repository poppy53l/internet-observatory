"""Proportion estimates with an explicit uncertainty interval.

The report states shares such as "27 of 78" with a Wilson score interval. The
interval is the standard binomial interval: it stays inside 0-100% and behaves
sensibly for small counts, unlike the normal approximation. It does not turn a
convenience sample into a random one; the report says so where the numbers are
presented.
"""

from __future__ import annotations

import math

#: Two-sided 95% normal quantile.
DEFAULT_Z = 1.96


def wilson_interval(successes: int, total: int, z: float = DEFAULT_Z) -> tuple[float, float]:
    """Return the Wilson score interval for ``successes`` out of ``total``.

    The result is a pair of proportions in ``[0, 1]``. With ``total == 0`` the
    interval is ``(0.0, 0.0)``, because there is nothing to estimate.
    """
    if successes < 0 or total < 0:
        raise ValueError("successes and total must be non-negative")
    if successes > total:
        raise ValueError("successes cannot exceed total")
    if total == 0:
        return (0.0, 0.0)

    proportion = successes / total
    denominator = 1 + z * z / total
    centre = (proportion + z * z / (2 * total)) / denominator
    margin = (
        z
        * math.sqrt(proportion * (1 - proportion) / total + z * z / (4 * total * total))
        / denominator
    )
    return (max(0.0, centre - margin), min(1.0, centre + margin))


def format_share(successes: int, total: int, z: float = DEFAULT_Z) -> str:
    """Format a count, its share, and the 95% interval as one string."""
    if total == 0:
        return "0/0"
    low, high = wilson_interval(successes, total, z=z)
    return (
        f"{successes}/{total} ({100 * successes / total:.0f}%; "
        f"95% CI {100 * low:.0f}\u2013{100 * high:.0f}%)"
    )
