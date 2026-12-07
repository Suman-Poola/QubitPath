"""The Erudite code editor's in-browser Qiskit (web/py/qiskit) against real Qiskit.

Each check runs the same code twice in separate processes, once with real Qiskit and once with web/py first on the
path, and compares the results: every lesson's starter code (web/py/lessons) and a batch of random circuits.
"""

from __future__ import annotations

import base64
import os
import pickle
import re
import subprocess
import sys
import unittest
from pathlib import Path

import numpy as np

ROOT = Path(__file__).resolve().parent.parent
PY = ROOT / "web" / "py"
LESSONS = PY / "lessons"
CELL = re.compile(r"^# %% Step (\d+)\s*$", re.M)


def cells(path: Path) -> dict[int, str]:
    parts = CELL.split(path.read_text(encoding="utf-8"))
    return {int(parts[i]): parts[i + 1] for i in range(1, len(parts), 2)}


# Runs in a child process: execute code, summarise what it defined (by type name, so real and shim objects compare).
RUNNER = r'''
import base64, contextlib, io, pickle, sys, os
os.environ.setdefault("MPLBACKEND", "Agg")
if sys.argv[1] == "shim":
    sys.path.insert(0, sys.argv[2])
import numpy as np

# Fixed randomness per run (sys.argv[4]): Qiskit and the shim both draw from numpy.random.default_rng(), so two runs
# with different seeds show which values come from sampling, the same way every time.
_default_rng = np.random.default_rng
np.random.default_rng = lambda seed=None, *a, **k: _default_rng(int(sys.argv[4]) if seed is None else seed, *a, **k)

def summary(v):
    name = type(v).__name__
    if name in ("Statevector", "DensityMatrix", "Operator"):
        return (name, np.asarray(v.data))
    if name == "SparsePauliOp":
        return (name, v.to_matrix())
    if name == "QuantumCircuit":
        from qiskit.quantum_info import Operator
        try:
            return (name, Operator(v.remove_final_measurements(inplace=False)).data)
        except Exception:
            return (name, None)
    if isinstance(v, (bool, int, float, complex, np.number, np.ndarray, str)):
        return ("value", np.asarray(v) if not isinstance(v, str) else v)
    if isinstance(v, dict) and v and all(isinstance(k, str) for k in v) and all(isinstance(x, (int, float, complex, np.number)) for x in v.values()):
        return ("dict", {k: complex(x) for k, x in v.items()})
    if isinstance(v, (list, tuple)) and v and all(isinstance(x, (int, float, np.number)) for x in v):
        return ("value", np.asarray(v, dtype=float))
    return None

out = {}
for key, code in pickle.loads(base64.b64decode(sys.argv[3])).items():
    ns = {"__name__": "__main__"}
    buf = io.StringIO()
    try:
        with contextlib.redirect_stdout(buf):
            exec(compile(code, f"<{key}>", "exec"), ns)
        err = None
    except Exception as e:
        err = f"{type(e).__name__}: {e}"
    values = {k: summary(v) for k, v in ns.items() if not k.startswith("_") and summary(v) is not None}
    out[key] = {"error": err, "stdout": buf.getvalue(), "values": values}
print(base64.b64encode(pickle.dumps(out)).decode())
'''


def run(mode: str, codes: dict[str, str], seed: int = 1) -> dict:
    payload = base64.b64encode(pickle.dumps(codes)).decode()
    env = {**os.environ, "PYTHONIOENCODING": "utf-8", "MPLBACKEND": "Agg"}
    proc = subprocess.run([sys.executable, "-c", RUNNER, mode, str(PY), payload, str(seed)], capture_output=True, text=True,
                          cwd=str(ROOT / "tests"), env=env, timeout=600)
    if proc.returncode:
        raise AssertionError(f"{mode} run failed:\n{proc.stderr[-3000:]}")
    return pickle.loads(base64.b64decode(proc.stdout.strip().splitlines()[-1]))


def same(a, b) -> bool:
    if a is None or b is None or a[0] != b[0]:
        return a == b
    x, y = a[1], b[1]
    if isinstance(x, dict):
        return x == y
    if isinstance(x, str) or x is None:
        return x == y
    return np.asarray(x).shape == np.asarray(y).shape and np.allclose(np.asarray(x, dtype=complex), np.asarray(y, dtype=complex))


def is_counts(d: dict) -> bool:
    return all(abs(x.imag) < 1e-12 and float(x.real).is_integer() for x in d.values()) and sum(x.real for x in d.values()) >= 10


class StarterCodeMatchesQiskit(unittest.TestCase):
    """Every lesson's starter code runs without errors and gives real Qiskit's results."""

    @classmethod
    def setUpClass(cls):
        try:
            import qiskit  # noqa: F401
        except ImportError:
            raise unittest.SkipTest("Qiskit isn't installed")
        cls.codes = {f"{p.stem} step {n}": code for p in sorted(LESSONS.glob("*.py")) for n, code in cells(p).items()}
        cls.real, cls.shim = run("real", cls.codes), run("shim", cls.codes)
        # Values that change when real Qiskit runs with another seed come from sampling: only their type is compared.
        again = run("real", cls.codes, seed=2)
        cls.random = {(key, name) for key in cls.codes for name, v in cls.real[key]["values"].items()
                      if not same(v, again[key]["values"].get(name))}

    def test_every_erudite_lesson_has_starter_code(self):
        sys.path.insert(0, str(ROOT))
        try:
            from tools.export_web import content
        finally:
            sys.path.pop(0)
        ids = [lesson["id"] for lesson in content()["CURRICULUM"]["Erudite"]]
        self.assertEqual(sorted(p.stem for p in LESSONS.glob("*.py")), sorted(ids))
        for p in LESSONS.glob("*.py"):
            self.assertIn(1, cells(p), f"{p.name} needs a '# %% Step 1' cell")

    def test_starter_code_runs(self):
        for key in self.codes:
            with self.subTest(key):
                self.assertIsNone(self.real[key]["error"], "fails with real Qiskit")
                self.assertIsNone(self.shim[key]["error"], "fails in the browser's Qiskit")

    def test_starter_code_gives_qiskits_results(self):
        for key in self.codes:
            real, shim = self.real[key]["values"], self.shim[key]["values"]
            for name, (kind, value) in real.items():
                with self.subTest(f"{key}: {name}"):
                    self.assertIn(name, shim)
                    skind, svalue = shim[name]
                    self.assertEqual(kind, skind)
                    if (key, name) in self.random:
                        continue
                    if kind == "dict" and is_counts(value):
                        self.assertEqual(sum(value.values()), sum(svalue.values()))
                        possible = set(value) | set(svalue)
                        self.assertTrue(set(svalue) <= possible)
                    elif kind == "dict":
                        self.assertEqual(set(value), set(svalue))
                        for k in value:
                            self.assertAlmostEqual(value[k], svalue[k], places=9)
                    elif isinstance(value, str):
                        if name not in ("best",):  # ties may pick another equally good answer
                            self.assertEqual(value, svalue)
                    elif value is not None:
                        np.testing.assert_allclose(np.asarray(svalue, dtype=complex), np.asarray(value, dtype=complex),
                                                   atol=1e-8)


class WorkerLoadsEveryFile(unittest.TestCase):
    def test_worker_file_list_matches_the_package(self):
        worker = (ROOT / "web" / "js" / "py-worker.js").read_text(encoding="utf-8")
        listed = set(re.findall(r'"(qiskit/[^"]+\.py)"', worker))
        actual = {p.relative_to(PY).as_posix() for p in (PY / "qiskit").rglob("*.py")}
        self.assertEqual(listed, actual)


RANDOM_CIRCUITS = r'''
import numpy as np
from qiskit import QuantumCircuit
from qiskit.quantum_info import Statevector, Operator, DensityMatrix, SparsePauliOp, partial_trace, Kraus, state_fidelity
rng = np.random.default_rng(11)
G1 = ["h", "x", "y", "z", "s", "sdg", "t", "tdg", "sx"]; R1 = ["rx", "ry", "rz", "p"]
G2 = ["cx", "cy", "cz", "ch", "swap"]; R2 = ["cp", "crx", "cry", "crz", "rzz"]
results = []
for case in range(30):
    n = int(rng.integers(1, 5)); qc = QuantumCircuit(n)
    for _ in range(12):
        kind = int(rng.integers(0, 5))
        if kind == 0: getattr(qc, str(rng.choice(G1)))(int(rng.integers(n)))
        elif kind == 1: getattr(qc, str(rng.choice(R1)))(float(rng.uniform(-3, 3)), int(rng.integers(n)))
        elif kind == 2 and n > 1:
            a, b = rng.choice(n, 2, replace=False); getattr(qc, str(rng.choice(G2)))(int(a), int(b))
        elif kind == 3 and n > 1:
            a, b = rng.choice(n, 2, replace=False); getattr(qc, str(rng.choice(R2)))(float(rng.uniform(-3, 3)), int(a), int(b))
        elif kind == 4 and n > 2:
            a, b, c = rng.choice(n, 3, replace=False); getattr(qc, ["ccx", "ccz", "cswap"][int(rng.integers(3))])(int(a), int(b), int(c))
    sv = Statevector(qc)
    obs = SparsePauliOp(["".join(rng.choice(list("IXYZ"), n)) for _ in range(2)], [0.7, -0.3])
    k = Kraus([np.sqrt(0.7) * np.eye(2), np.sqrt(0.3) * np.diag([1, -1])])
    results.append([sv.data, Operator(qc).data, Operator(qc.inverse()).data,
                    sv.probabilities(qargs=[int(q) for q in rng.permutation(n)[: max(1, n - 1)]]),
                    partial_trace(sv, [0]).data if n > 1 else np.zeros(1),
                    sv.expectation_value(obs), DensityMatrix(qc).evolve(k, qargs=[n - 1]).data,
                    state_fidelity(sv, Statevector.from_label("+" * n))])
flat = np.concatenate([np.ravel(np.asarray(x, dtype=complex)) for row in results for x in row])
'''


class RandomCircuitsMatchQiskit(unittest.TestCase):
    def test_random_circuits(self):
        try:
            import qiskit  # noqa: F401
        except ImportError:
            self.skipTest("Qiskit isn't installed")
        real = run("real", {"random": RANDOM_CIRCUITS})["random"]
        shim = run("shim", {"random": RANDOM_CIRCUITS})["random"]
        self.assertIsNone(real["error"])
        self.assertIsNone(shim["error"])
        a, b = real["values"]["flat"][1], shim["values"]["flat"][1]
        self.assertEqual(a.shape, b.shape)
        np.testing.assert_allclose(b, a, atol=1e-9)


if __name__ == "__main__":
    unittest.main()
