"""Grading for the Circuit Playground / Quantum Lab prediction (app.py's "Quantum Lab" page).

The learner predicts the ideal outcome pattern before running a circuit. Kept
out of app.py so tests can check the grading without starting Streamlit.
"""

from __future__ import annotations

import math

PREDICTIONS = ["Mostly 0", "Mostly 1", "Balanced outcomes", "Only correlated all-zero/all-one outcomes"]
# "Balanced" means each outcome's ideal chance is within this distance of 50%.
BALANCED_BAND = 0.10
BALANCED_HELP = "Balanced means each outcome comes up between 40% and 60% of the time."


def ry_probability_of_one(theta: float) -> float:
    """P(1) after RY(theta) on |0>: sin²(theta/2)."""
    return math.sin(theta / 2) ** 2


def expected_prediction(experiment: str, theta: float = 0.0) -> str:
    """The prediction that matches ``experiment``'s ideal outcome pattern."""
    if experiment == "Quantum coin (H gate)":
        return "Balanced outcomes"
    if experiment in ("Bell entanglement", "Three-qubit GHZ"):
        return "Only correlated all-zero/all-one outcomes"
    p1 = ry_probability_of_one(theta)
    if abs(p1 - 0.5) <= BALANCED_BAND + 1e-9:
        return "Balanced outcomes"
    return "Mostly 1" if p1 > 0.5 else "Mostly 0"
