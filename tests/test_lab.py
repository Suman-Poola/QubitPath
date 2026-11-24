"""Quantum Lab prediction grading (ui/lab.py), checked against Qiskit.

Run from the repo root:  python -m unittest tests.test_lab
"""

from __future__ import annotations

import math
import sys
import unittest
from pathlib import Path

ROOT = Path(__file__).resolve().parents[1]
sys.path.insert(0, str(ROOT))

from qiskit import QuantumCircuit  # noqa: E402
from qiskit.quantum_info import Statevector  # noqa: E402

from ui.lab import PREDICTIONS, expected_prediction, ry_probability_of_one  # noqa: E402


def qiskit_p1(theta: float) -> float:
    qc = QuantumCircuit(1)
    qc.ry(theta, 0)
    return float(Statevector.from_instruction(qc).probabilities()[1])


class TestRyGrading(unittest.TestCase):
    def test_probability_matches_qiskit(self):
        for step in range(0, 126):
            theta = step * 0.05
            self.assertAlmostEqual(ry_probability_of_one(theta), qiskit_p1(theta), places=9)

    def test_near_half_is_balanced(self):
        # The slider moves in steps of 0.05, so it never lands exactly on pi/2. 1.55 gives P(1) = 48.9%;
        # it used to be graded "Mostly 0".
        for theta in (math.pi / 2, 1.55, 1.60, 3 * math.pi / 2, 4.70, 4.75):
            with self.subTest(theta=theta):
                self.assertEqual(expected_prediction("Custom Ry rotation", theta), "Balanced outcomes")

    def test_band_edges_are_40_and_60_percent(self):
        low, high = 2 * math.asin(math.sqrt(0.4)), 2 * math.asin(math.sqrt(0.6))
        self.assertEqual(expected_prediction("Custom Ry rotation", low), "Balanced outcomes")
        self.assertEqual(expected_prediction("Custom Ry rotation", high), "Balanced outcomes")
        self.assertEqual(expected_prediction("Custom Ry rotation", low - 0.01), "Mostly 0")
        self.assertEqual(expected_prediction("Custom Ry rotation", high + 0.01), "Mostly 1")

    def test_every_slider_angle_agrees_with_qiskit(self):
        for step in range(0, 126):
            theta = step * 0.05
            p1 = qiskit_p1(theta)
            expected = "Balanced outcomes" if 0.4 <= p1 <= 0.6 else ("Mostly 1" if p1 > 0.5 else "Mostly 0")
            with self.subTest(theta=theta):
                self.assertEqual(expected_prediction("Custom Ry rotation", theta), expected)

    def test_other_experiments(self):
        self.assertEqual(expected_prediction("Quantum coin (H gate)"), "Balanced outcomes")
        for experiment in ("Bell entanglement", "Three-qubit GHZ"):
            self.assertEqual(expected_prediction(experiment), "Only correlated all-zero/all-one outcomes")
        for experiment in ("Quantum coin (H gate)", "Bell entanglement", "Three-qubit GHZ", "Custom Ry rotation"):
            self.assertIn(expected_prediction(experiment, 1.0), PREDICTIONS)


if __name__ == "__main__":
    unittest.main()
