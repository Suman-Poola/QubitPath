"""Ancillia's in-browser Qiskit (a subset of Qiskit's API; see _core.py)."""

from ._core import ClassicalRegister, QiskitError, QuantumCircuit, QuantumRegister, transpile

__version__ = "2.x subset (Ancillia's in-browser Qiskit)"
__all__ = ["ClassicalRegister", "QiskitError", "QuantumCircuit", "QuantumRegister", "transpile"]
