"""Ancillia's in-browser Qiskit: the part of Qiskit's API the Erudite lessons use, in plain Python + NumPy.

Real Qiskit can't run in the browser (parts of it are compiled Rust), so the code editor runs this instead. It
follows Qiskit's conventions: qubit 0 is the rightmost bit of a result string and the least significant bit of a
state-vector index, gates have Qiskit's matrices, and results come back in the same shapes
(``result[0].data.meas.get_counts()``, ``result[0].data.evs``). tests/test_ide.py runs every lesson's starter code
under both this and real Qiskit and checks they agree.
"""

from __future__ import annotations

import cmath
import math
from collections.abc import Iterable, Sequence

import numpy as np

__all__ = [
    "QiskitError", "QuantumCircuit", "Statevector", "DensityMatrix", "Operator", "Pauli", "SparsePauliOp", "Kraus",
    "partial_trace", "state_fidelity", "StatevectorSampler", "StatevectorEstimator", "transpile",
]

ATOL = 1e-10


class QiskitError(Exception):
    pass


QiskitError.__module__ = "qiskit.exceptions"  # how tracebacks name it, as in Qiskit


# ---------------------------------------------------------------------------
# Gate matrices (Qiskit's definitions; for multi-qubit gates, qargs[0] is the least significant bit)
# ---------------------------------------------------------------------------

S2 = 1 / math.sqrt(2)
I2 = np.eye(2, dtype=complex)
X = np.array([[0, 1], [1, 0]], dtype=complex)
Y = np.array([[0, -1j], [1j, 0]], dtype=complex)
Z = np.array([[1, 0], [0, -1]], dtype=complex)
H = np.array([[S2, S2], [S2, -S2]], dtype=complex)
PAULI = {"I": I2, "X": X, "Y": Y, "Z": Z}


def rx(t): c, s = math.cos(t / 2), math.sin(t / 2); return np.array([[c, -1j * s], [-1j * s, c]], dtype=complex)
def ry(t): c, s = math.cos(t / 2), math.sin(t / 2); return np.array([[c, -s], [s, c]], dtype=complex)
def rz(t): return np.array([[cmath.exp(-0.5j * t), 0], [0, cmath.exp(0.5j * t)]], dtype=complex)
def phase(l): return np.array([[1, 0], [0, cmath.exp(1j * l)]], dtype=complex)


def u(t, p, l):
    c, s = math.cos(t / 2), math.sin(t / 2)
    return np.array([[c, -cmath.exp(1j * l) * s], [cmath.exp(1j * p) * s, cmath.exp(1j * (p + l)) * c]], dtype=complex)


def rzz(t):
    a, b = cmath.exp(-0.5j * t), cmath.exp(0.5j * t)
    return np.diag([a, b, b, a]).astype(complex)


def controlled(m, num_ctrl=1):
    """The matrix of `m` controlled on the first `num_ctrl` qargs (the least significant bits)."""
    k = int(round(math.log2(m.shape[0])))
    dim = 2 ** (num_ctrl + k)
    out = np.eye(dim, dtype=complex)
    on = 2**num_ctrl - 1
    idx = [on + (j << num_ctrl) for j in range(2**k)]
    out[np.ix_(idx, idx)] = m
    return out


SWAP = np.array([[1, 0, 0, 0], [0, 0, 1, 0], [0, 1, 0, 0], [0, 0, 0, 1]], dtype=complex)
FIXED = {
    "id": I2, "x": X, "y": Y, "z": Z, "h": H,
    "s": phase(math.pi / 2), "sdg": phase(-math.pi / 2), "t": phase(math.pi / 4), "tdg": phase(-math.pi / 4),
    "sx": 0.5 * np.array([[1 + 1j, 1 - 1j], [1 - 1j, 1 + 1j]]), "sxdg": 0.5 * np.array([[1 - 1j, 1 + 1j], [1 + 1j, 1 - 1j]]),
    "swap": SWAP,
}


def apply_matrix(tensor: np.ndarray, m: np.ndarray, qubits: Sequence[int], n: int) -> np.ndarray:
    """Apply `m` to `qubits` of `tensor` (shape [2]*n + extra axes, axis 0 = qubit n-1)."""
    k = len(qubits)
    axes = [n - 1 - qubits[k - 1 - j] for j in range(k)]  # m's big-endian axes: qubits[k-1] ... qubits[0]
    mt = m.reshape([2] * (2 * k))
    out = np.tensordot(mt, tensor, axes=(list(range(k, 2 * k)), axes))
    return np.moveaxis(out, list(range(k)), axes)


def embed(m: np.ndarray, qubits: Sequence[int], n: int) -> np.ndarray:
    """`m` on `qubits` as a 2**n x 2**n matrix."""
    dim = 2**n
    eye = np.eye(dim, dtype=complex).reshape([2] * n + [dim])
    return apply_matrix(eye, m, list(qubits), n).reshape(dim, dim)


def _bits(i: int, n: int) -> str:
    return format(i, f"0{n}b") if n else ""


# ---------------------------------------------------------------------------
# Circuits
# ---------------------------------------------------------------------------

class Instruction:
    def __init__(self, name, qubits, params=(), clbits=(), matrix=None, label=None):
        self.name, self.qubits, self.params, self.clbits = name, tuple(qubits), tuple(params), tuple(clbits)
        self.matrix, self.label = matrix, label

    @property
    def operation(self):
        return self

    @property
    def num_qubits(self):
        return len(self.qubits)

    def __repr__(self):
        p = f", params={list(self.params)}" if self.params else ""
        return f"CircuitInstruction(name='{self.name}', qubits={list(self.qubits)}{p})"


class ClassicalRegister:
    def __init__(self, size, name="c"):
        self.size, self.name = size, name

    def __len__(self):
        return self.size


class QuantumRegister:
    def __init__(self, size, name="q"):
        self.size, self.name = size, name

    def __len__(self):
        return self.size


class QuantumCircuit:
    """A quantum circuit. ``QuantumCircuit(n)`` or ``QuantumCircuit(n, m)`` for n qubits and m classical bits."""

    def __init__(self, *regs, name=None):
        self.num_qubits, self.cregs, self.data, self.name = 0, [], [], name or "circuit"
        ints = [r for r in regs if isinstance(r, int)]
        if len(ints) > 2:
            raise QiskitError("QuantumCircuit takes at most two integers: qubits and classical bits.")
        if ints:
            self.num_qubits = ints[0]
            if len(ints) > 1 and ints[1]:
                self.cregs.append(ClassicalRegister(ints[1], "c"))
        for r in regs:
            if isinstance(r, QuantumRegister):
                self.num_qubits += r.size
            elif isinstance(r, ClassicalRegister):
                self.cregs.append(r)
        if self.num_qubits > 16:
            raise QiskitError("The in-browser simulator handles up to 16 qubits.")

    # -- sizes ------------------------------------------------------------
    @property
    def num_clbits(self):
        return sum(r.size for r in self.cregs)

    @property
    def qubits(self):
        return list(range(self.num_qubits))

    @property
    def clbits(self):
        return list(range(self.num_clbits))

    def __len__(self):
        return len(self.data)

    def size(self):
        return sum(1 for i in self.data if i.name != "barrier")

    def depth(self):
        level = [0] * (self.num_qubits + self.num_clbits)
        for ins in self.data:
            if ins.name == "barrier":
                continue
            wires = list(ins.qubits) + [self.num_qubits + c for c in ins.clbits]
            d = max(level[w] for w in wires) + 1
            for w in wires:
                level[w] = d
        return max(level, default=0)

    def count_ops(self):
        out = {}
        for ins in self.data:
            out[ins.name] = out.get(ins.name, 0) + 1
        return dict(sorted(out.items(), key=lambda kv: -kv[1]))

    # -- building ---------------------------------------------------------
    def _q(self, q):
        if isinstance(q, (list, tuple, range)):
            return [self._q(x) for x in q]
        q = int(q)
        if q < 0:
            q += self.num_qubits
        if not 0 <= q < self.num_qubits:
            raise QiskitError(f"Index {q} out of range for a circuit with {self.num_qubits} qubit(s).")
        return q

    def append(self, ins):
        self.data.append(ins)
        return self

    def _gate(self, name, qubits, params=(), matrix=None):
        qubits = [self._q(q) for q in qubits]
        if len(set(qubits)) != len(qubits):
            raise QiskitError(f"Duplicate qubit arguments for {name}: {qubits}.")
        return self.append(Instruction(name, qubits, params, matrix=matrix))

    def _each(self, name, qubit, *params):
        for q in (qubit if isinstance(qubit, (list, tuple, range)) else [qubit]):
            self._gate(name, [q], params)
        return self

    def id(self, q): return self._each("id", q)
    def x(self, q): return self._each("x", q)
    def y(self, q): return self._each("y", q)
    def z(self, q): return self._each("z", q)
    def h(self, q): return self._each("h", q)
    def s(self, q): return self._each("s", q)
    def sdg(self, q): return self._each("sdg", q)
    def t(self, q): return self._each("t", q)
    def tdg(self, q): return self._each("tdg", q)
    def sx(self, q): return self._each("sx", q)
    def sxdg(self, q): return self._each("sxdg", q)
    def rx(self, theta, q): return self._each("rx", q, float(theta))
    def ry(self, theta, q): return self._each("ry", q, float(theta))
    def rz(self, phi, q): return self._each("rz", q, float(phi))
    def p(self, lam, q): return self._each("p", q, float(lam))
    def u(self, theta, phi, lam, q): return self._each("u", q, float(theta), float(phi), float(lam))
    def cx(self, c, t): return self._gate("cx", [c, t])
    def cy(self, c, t): return self._gate("cy", [c, t])
    def cz(self, c, t): return self._gate("cz", [c, t])
    def ch(self, c, t): return self._gate("ch", [c, t])
    def cp(self, lam, c, t): return self._gate("cp", [c, t], [float(lam)])
    def crx(self, theta, c, t): return self._gate("crx", [c, t], [float(theta)])
    def cry(self, theta, c, t): return self._gate("cry", [c, t], [float(theta)])
    def crz(self, theta, c, t): return self._gate("crz", [c, t], [float(theta)])
    def swap(self, a, b): return self._gate("swap", [a, b])
    def rzz(self, theta, a, b): return self._gate("rzz", [a, b], [float(theta)])
    def ccx(self, c1, c2, t): return self._gate("ccx", [c1, c2, t])
    def ccz(self, c1, c2, t): return self._gate("ccz", [c1, c2, t])
    def cswap(self, c, a, b): return self._gate("cswap", [c, a, b])
    def mcx(self, controls, target): return self._gate("mcx", [*self._q(list(controls)), target])
    cnot, toffoli = cx, ccx

    def mcp(self, lam, controls, target):
        return self._gate("mcp", [*self._q(list(controls)), target], [float(lam)])

    def unitary(self, matrix, qubits, label=None):
        m = np.asarray(matrix.data if isinstance(matrix, Operator) else matrix, dtype=complex)
        qubits = self._q(list(qubits) if isinstance(qubits, (list, tuple, range)) else [qubits])
        if m.shape != (2 ** len(qubits),) * 2 or not np.allclose(m @ m.conj().T, np.eye(m.shape[0]), atol=1e-8):
            raise QiskitError("Input matrix is not unitary, or doesn't match the number of qubits.")
        return self._gate(label or "unitary", qubits, matrix=m)

    def barrier(self, *qubits):
        qs = [q for x in qubits for q in (x if isinstance(x, (list, tuple, range)) else [x])] or self.qubits
        return self.append(Instruction("barrier", [self._q(q) for q in qs]))

    def measure(self, qubit, cbit):
        qs = qubit if isinstance(qubit, (list, tuple, range)) else [qubit]
        cs = cbit if isinstance(cbit, (list, tuple, range)) else [cbit]
        if len(qs) != len(cs):
            raise QiskitError("measure needs the same number of qubits and classical bits.")
        for q, c in zip(qs, cs):
            if not 0 <= int(c) < self.num_clbits:
                raise QiskitError(f"Classical bit {c} doesn't exist: this circuit has {self.num_clbits}. "
                                  "Create it with QuantumCircuit(qubits, clbits), or use measure_all().")
            self.append(Instruction("measure", [self._q(q)], clbits=[int(c)]))
        return self

    def measure_all(self, inplace=True, add_bits=True):
        qc = self if inplace else self.copy()
        start = qc.num_clbits
        qc.cregs.append(ClassicalRegister(qc.num_qubits, "meas"))
        qc.barrier()
        for q in range(qc.num_qubits):
            qc.append(Instruction("measure", [q], clbits=[start + q]))
        return None if inplace else qc

    def remove_final_measurements(self, inplace=True):
        qc = self if inplace else self.copy()
        qc.data = [i for i in qc.data if i.name != "measure"]
        while qc.data and qc.data[-1].name == "barrier":
            qc.data.pop()
        qc.cregs = [r for r in qc.cregs if r.name != "meas"]
        return None if inplace else qc

    def copy(self, name=None):
        qc = QuantumCircuit(name=name or self.name)
        qc.num_qubits, qc.cregs, qc.data = self.num_qubits, list(self.cregs), list(self.data)
        return qc

    def compose(self, other, qubits=None, front=False, inplace=False):
        qubits = list(range(other.num_qubits)) if qubits is None else self._q(list(qubits))
        moved = [Instruction(i.name, [qubits[q] for q in i.qubits], i.params, i.clbits, i.matrix) for i in other.data]
        qc = self if inplace else self.copy()
        qc.data = moved + qc.data if front else qc.data + moved
        return None if inplace else qc

    def inverse(self):
        qc = self.copy()
        out = []
        for i in reversed(self.data):
            if i.name == "measure":
                raise QiskitError("Can't invert a circuit with measurements.")
            if i.name == "barrier":
                out.append(i)
                continue
            m = _matrix(i).conj().T
            out.append(Instruction(i.name + "_dg" if not i.params else i.name, i.qubits,
                                   [-p for p in i.params] if i.name in ROTATIONS else i.params, matrix=m))
        qc.data = out
        return qc

    def tensor(self, other):
        qc = QuantumCircuit(self.num_qubits + other.num_qubits)
        qc.compose(other, range(other.num_qubits), inplace=True)
        qc.compose(self, range(other.num_qubits, qc.num_qubits), inplace=True)
        return qc

    # -- output -----------------------------------------------------------
    def draw(self, output="text", **_):
        if output not in ("text", None):
            print(f"(The in-browser Qiskit draws circuits as text; output='{output}' isn't available.)")
        return TextDrawing(draw_text(self))

    def __str__(self):
        return draw_text(self)

    def __repr__(self):
        return f"<QuantumCircuit '{self.name}': {self.num_qubits} qubits, {self.num_clbits} clbits, {len(self.data)} instructions>"

    def __eq__(self, other):
        return isinstance(other, QuantumCircuit) and Operator(self).equiv(Operator(other))

    __hash__ = object.__hash__


ROTATIONS = {"rx", "ry", "rz", "p", "cp", "crx", "cry", "crz", "rzz", "mcp"}


def _matrix(ins: Instruction) -> np.ndarray:
    if ins.matrix is not None:
        return ins.matrix
    n, p = ins.name, ins.params
    if n in FIXED:
        return FIXED[n]
    single = {"rx": rx, "ry": ry, "rz": rz, "p": phase}
    if n in single:
        return single[n](p[0])
    if n == "u":
        return u(*p)
    if n in ("cx", "cy", "cz", "ch"):
        return controlled({"cx": X, "cy": Y, "cz": Z, "ch": H}[n])
    if n in ("cp", "crx", "cry", "crz"):
        return controlled({"cp": phase, "crx": rx, "cry": ry, "crz": rz}[n](p[0]))
    if n == "rzz":
        return rzz(p[0])
    if n == "ccx":
        return controlled(X, 2)
    if n == "ccz":
        return controlled(Z, 2)
    if n == "cswap":
        return controlled(SWAP, 1)
    if n == "mcx":
        return controlled(X, len(ins.qubits) - 1)
    if n == "mcp":
        return controlled(phase(p[0]), len(ins.qubits) - 1)
    raise QiskitError(f"Unknown gate {n}")


class TextDrawing(str):
    """What ``qc.draw()`` returns: the drawing as text (prints, and shows as the last line of a cell)."""

    def __repr__(self):
        return str(self)


def draw_text(qc: QuantumCircuit) -> str:
    n = qc.num_qubits
    names = [f"q_{q}: " for q in range(n)]
    cname = "c: " if qc.num_clbits else ""
    width = max(len(s) for s in names + [cname])
    rows = [s.rjust(width) for s in names]
    crow = cname.rjust(width) if qc.num_clbits else None
    short = {"cx": "X", "cy": "Y", "cz": "Z", "ch": "H", "ccx": "X", "ccz": "Z", "mcx": "X", "cp": "P", "crx": "Rx",
             "cry": "Ry", "crz": "Rz", "mcp": "P", "rx": "Rx", "ry": "Ry", "rz": "Rz", "p": "P", "sdg": "Sdg",
             "tdg": "Tdg", "sx": "√X", "sxdg": "√Xdg", "id": "I", "u": "U"}
    ctrls = {"cx": 1, "cy": 1, "cz": 1, "ch": 1, "cp": 1, "crx": 1, "cry": 1, "crz": 1, "ccx": 2, "ccz": 2, "cswap": 1}
    for ins in qc.data:
        cells = {}
        if ins.name == "barrier":
            for q in ins.qubits:
                cells[q] = "░"
        elif ins.name == "measure":
            cells[ins.qubits[0]] = "M"
        elif ins.name in ("swap", "cswap"):
            nc = ctrls.get(ins.name, 0)
            for q in ins.qubits[:nc]:
                cells[q] = "■"
            for q in ins.qubits[nc:]:
                cells[q] = "x"
        elif ins.name == "rzz":
            for q in ins.qubits:
                cells[q] = f"Rzz({ins.params[0]:.2f})"
        else:
            nc = ctrls.get(ins.name, len(ins.qubits) - 1 if ins.name in ("mcx", "mcp") else 0)
            label = short.get(ins.name, ins.name.upper() if len(ins.name) <= 2 else ins.name)
            if ins.params and ins.name in ROTATIONS | {"u"}:
                label += "(" + ",".join(f"{p:.2f}" for p in ins.params) + ")"
            for q in ins.qubits[:nc]:
                cells[q] = "■"
            for q in ins.qubits[nc:]:
                cells[q] = label
        span = range(min(ins.qubits), max(ins.qubits) + 1)
        w = max(len(c) for c in cells.values()) + 2
        for q in range(n):
            c = cells.get(q)
            if c is None:
                rows[q] += ("─" * (w // 2) + "┼" + "─" * (w - w // 2 - 1)) if (q in span and len(ins.qubits) > 1 and ins.name != "barrier") else "─" * w
            else:
                pad = w - len(c)
                rows[q] += "─" * (pad // 2) + c + "─" * (pad - pad // 2)
        if crow is not None:
            crow += (("═" * (w // 2) + str(ins.clbits[0]) + "═" * (w - w // 2 - 1)) if ins.name == "measure" else "═" * w)
    rows = [r + "─" for r in rows]
    if crow is not None:
        rows.append(crow + "═")
    return "\n".join(rows)


def transpile(circuits, *_, **__):
    """No hardware here, so transpiling returns the circuit unchanged."""
    return circuits


# ---------------------------------------------------------------------------
# States and operators
# ---------------------------------------------------------------------------

def _gates_only(qc: QuantumCircuit, what: str):
    for ins in qc.data:
        if ins.name == "measure":
            raise QiskitError(f"Cannot apply instruction with classical bits: measure. {what} describes the state "
                              "before measurement: remove the measurements (or use qc.remove_final_measurements()).")
    return [i for i in qc.data if i.name != "barrier"]


def _circuit_state(qc: QuantumCircuit, data=None) -> np.ndarray:
    n = qc.num_qubits
    psi = np.zeros(2**n, dtype=complex) if data is None else np.array(data, dtype=complex)
    if data is None:
        psi[0] = 1
    t = psi.reshape([2] * n) if n else psi
    for ins in _gates_only(qc, "A Statevector"):
        t = apply_matrix(t, _matrix(ins), ins.qubits, n)
    return t.reshape(-1)


def _fmt_array(name: str, data: np.ndarray, tail: str) -> str:
    prefix = f"{name}("
    body = np.array2string(data, separator=", ", prefix=prefix)
    return f"{prefix}{body},\n{' ' * len(prefix)}{tail})"


def _num_qubits(dim: int) -> int:
    n = int(round(math.log2(dim))) if dim else 0
    if 2**n != dim:
        raise QiskitError(f"Dimension {dim} isn't a power of 2.")
    return n


def _as_matrix(oper, n=None) -> np.ndarray:
    if isinstance(oper, (SparsePauliOp, Pauli)):
        return oper.to_matrix()
    if isinstance(oper, str):
        return Pauli(oper).to_matrix()
    if isinstance(oper, Operator):
        return oper.data
    if isinstance(oper, QuantumCircuit):
        return Operator(oper).data
    return np.asarray(oper, dtype=complex)


def _qargs_matrix(oper, qargs, n) -> np.ndarray:
    m = _as_matrix(oper)
    return m if qargs is None else embed(m, list(qargs), n)


def _probs_dict(probs: np.ndarray, decimals=None) -> dict:
    n = _num_qubits(len(probs))
    out = {}
    for i, p in enumerate(probs):
        if p > ATOL:
            out[_bits(i, n)] = round(float(p), decimals) if decimals is not None else float(p)
    return out


def _marginal(probs: np.ndarray, qargs, n) -> np.ndarray:
    if qargs is None:
        return probs
    qargs = list(qargs)
    t = probs.reshape([2] * n)
    keep = [n - 1 - q for q in reversed(qargs)]
    other = tuple(a for a in range(n) if a not in keep)
    t = t.sum(axis=other) if other else t
    order = sorted(keep)
    t = np.transpose(t, [order.index(a) for a in keep])
    return t.reshape(-1)


class Counts(dict):
    """Measurement counts, {bitstring: count}, as Qiskit returns them."""

    def most_frequent(self):
        return max(self, key=self.get)

    def int_outcomes(self):
        return {int(k, 2): v for k, v in self.items()}


def _sample(probs: np.ndarray, shots: int, rng) -> np.ndarray:
    probs = np.clip(probs.real, 0, None)
    return rng.choice(len(probs), size=int(shots), p=probs / probs.sum())


class Statevector:
    """A pure state. ``Statevector(qc)`` or ``Statevector.from_instruction(qc)`` simulates a circuit."""

    def __init__(self, data, dims=None):
        if isinstance(data, QuantumCircuit):
            self.data = _circuit_state(data)
        elif isinstance(data, Statevector):
            self.data = data.data.copy()
        else:
            self.data = np.asarray(data, dtype=complex).reshape(-1)
        self.num_qubits = _num_qubits(len(self.data))

    @classmethod
    def from_instruction(cls, qc):
        return cls(qc)

    @classmethod
    def from_label(cls, label: str):
        states = {"0": [1, 0], "1": [0, 1], "+": [S2, S2], "-": [S2, -S2], "r": [S2, 1j * S2], "l": [S2, -1j * S2]}
        data = np.array([1], dtype=complex)
        for ch in label:
            if ch not in states:
                raise QiskitError(f"Label characters must be 0, 1, +, -, r or l (got {ch!r}).")
            data = np.kron(data, np.array(states[ch], dtype=complex))
        return cls(data)

    @classmethod
    def from_int(cls, i, dims):
        data = np.zeros(dims, dtype=complex)
        data[i] = 1
        return cls(data)

    def dims(self):
        return (2,) * self.num_qubits

    @property
    def dim(self):
        return len(self.data)

    def __len__(self):
        return len(self.data)

    def __getitem__(self, key):
        return self.data[int(key, 2) if isinstance(key, str) else key]

    def __array__(self, dtype=None, copy=None):
        return np.asarray(self.data, dtype=dtype)

    def __repr__(self):
        return _fmt_array("Statevector", self.data, f"dims={self.dims()}")

    def __eq__(self, other):
        return isinstance(other, Statevector) and np.allclose(self.data, other.data, atol=1e-8)

    def __add__(self, other): return Statevector(self.data + other.data)
    def __sub__(self, other): return Statevector(self.data - other.data)
    def __mul__(self, c): return Statevector(self.data * c)
    __rmul__ = __mul__
    def __truediv__(self, c): return Statevector(self.data / c)

    def is_valid(self, atol=1e-8, rtol=1e-5):
        return bool(np.isclose(np.linalg.norm(self.data), 1, atol=atol, rtol=rtol))

    def probabilities(self, qargs=None, decimals=None):
        p = _marginal(np.abs(self.data) ** 2, qargs, self.num_qubits)
        return np.round(p, decimals) if decimals is not None else p

    def probabilities_dict(self, qargs=None, decimals=None):
        return _probs_dict(self.probabilities(qargs), decimals)

    def sample_counts(self, shots, qargs=None):
        probs = self.probabilities(qargs)
        n = _num_qubits(len(probs))
        draws = _sample(probs, shots, np.random.default_rng())
        out = Counts()
        for k in sorted(set(draws.tolist())):
            out[_bits(k, n)] = int((draws == k).sum())
        return out

    def sample_memory(self, shots, qargs=None):
        probs = self.probabilities(qargs)
        n = _num_qubits(len(probs))
        return np.array([_bits(k, n) for k in _sample(probs, shots, np.random.default_rng())])

    def evolve(self, other, qargs=None):
        if isinstance(other, QuantumCircuit):
            if qargs is not None:
                big = QuantumCircuit(self.num_qubits).compose(other, qargs)
                return Statevector(_circuit_state(big, self.data))
            return Statevector(_circuit_state(other, self.data))
        return Statevector(_qargs_matrix(other, qargs, self.num_qubits) @ self.data)

    def tensor(self, other):
        return Statevector(np.kron(self.data, other.data))

    def expand(self, other):
        return Statevector(np.kron(other.data, self.data))

    def inner(self, other):
        return complex(np.vdot(self.data, other.data))

    def equiv(self, other, rtol=1e-5, atol=1e-8):
        other = other if isinstance(other, Statevector) else Statevector(other)
        if len(other.data) != len(self.data):
            return False
        return bool(np.isclose(abs(np.vdot(self.data, other.data)), 1, rtol=rtol, atol=atol)
                    and np.isclose(np.linalg.norm(self.data), np.linalg.norm(other.data), rtol=rtol, atol=atol))

    def expectation_value(self, oper, qargs=None):
        m = _qargs_matrix(oper, qargs, self.num_qubits)
        return complex(np.vdot(self.data, m @ self.data))

    def to_dict(self, decimals=None):
        out = {}
        for i, a in enumerate(self.data):
            if abs(a) > ATOL:
                out[_bits(i, self.num_qubits)] = complex(np.round(a, decimals)) if decimals is not None else complex(a)
        return out

    def to_operator(self):
        return Operator(np.outer(self.data, self.data.conj()))

    def conjugate(self):
        return Statevector(self.data.conj())

    def draw(self, output="text", **_):
        if output == "latex" or output == "latex_source":
            return LatexText(state_latex(self.data))
        return TextDrawing(repr(self))

    def _repr_latex_(self):
        return state_latex(self.data)


class LatexText(str):
    """A LaTeX string; the code editor renders it as math when it's the last line of a cell."""

    def _repr_latex_(self):
        return str(self)

    def __repr__(self):
        return str(self)


def _amp_latex(a: complex) -> str:
    for val, tex in ((S2, r"\frac{\sqrt{2}}{2}"), (0.5, r"\frac{1}{2}"), (1, "")):
        for sign, s in ((1, ""), (-1, "-")):
            if abs(a - sign * val) < 1e-9:
                return s + tex
            if abs(a - sign * 1j * val) < 1e-9:
                return s + (tex + " i" if tex else "i")
    if abs(a.imag) < 1e-9:
        return f"{a.real:.4g}"
    if abs(a.real) < 1e-9:
        return f"{a.imag:.4g}i"
    return f"({a.real:.4g}{a.imag:+.4g}i)"


def state_latex(data: np.ndarray) -> str:
    n = _num_qubits(len(data))
    terms = []
    for i, a in enumerate(data):
        if abs(a) > 1e-9:
            c = _amp_latex(complex(a))
            term = f"{c} |{_bits(i, n)}\\rangle"
            terms.append(term if not terms or term.startswith("-") else "+ " + term)
    return " ".join(terms).replace("+ -", "- ") or "0"


class Operator:
    """A matrix. ``Operator(qc)`` is a circuit's unitary; ``Operator.from_label('XZ')`` a tensor of Paulis."""

    def __init__(self, data):
        if isinstance(data, QuantumCircuit):
            n = data.num_qubits
            dim = 2**n
            t = np.eye(dim, dtype=complex).reshape([2] * n + [dim])
            for ins in _gates_only(data, "An Operator"):
                t = apply_matrix(t, _matrix(ins), ins.qubits, n)
            self.data = t.reshape(dim, dim)
        elif isinstance(data, Operator):
            self.data = data.data.copy()
        elif isinstance(data, (Pauli, SparsePauliOp)):
            self.data = data.to_matrix()
        else:
            self.data = np.asarray(data, dtype=complex)
        self.num_qubits = _num_qubits(self.data.shape[0])

    @classmethod
    def from_label(cls, label):
        m = np.array([[1]], dtype=complex)
        extra = {"H": H, "S": FIXED["s"], "T": FIXED["t"], "0": np.diag([1, 0]), "1": np.diag([0, 1])}
        for ch in label:
            m = np.kron(m, PAULI.get(ch, extra.get(ch)))
        return cls(m)

    def __repr__(self):
        d = (2,) * self.num_qubits
        return _fmt_array("Operator", self.data, f"input_dims={d}, output_dims={d}")

    def __array__(self, dtype=None, copy=None):
        return np.asarray(self.data, dtype=dtype)

    def __eq__(self, other):
        return isinstance(other, Operator) and np.allclose(self.data, other.data, atol=1e-8)

    def __matmul__(self, other): return Operator(self.data @ _as_matrix(other))
    def __mul__(self, c): return Operator(self.data * c)
    __rmul__ = __mul__
    def __add__(self, other): return Operator(self.data + _as_matrix(other))
    def __sub__(self, other): return Operator(self.data - _as_matrix(other))

    def compose(self, other, qargs=None):
        """self, then other (matrix other · self)."""
        return Operator(_qargs_matrix(other, qargs, self.num_qubits) @ self.data)

    def dot(self, other, qargs=None):
        return Operator(self.data @ _qargs_matrix(other, qargs, self.num_qubits))

    def tensor(self, other): return Operator(np.kron(self.data, _as_matrix(other)))
    def expand(self, other): return Operator(np.kron(_as_matrix(other), self.data))
    def adjoint(self): return Operator(self.data.conj().T)
    def conjugate(self): return Operator(self.data.conj())
    def transpose(self): return Operator(self.data.T)
    def power(self, k): return Operator(np.linalg.matrix_power(self.data, k))
    def to_matrix(self): return self.data

    def is_unitary(self, atol=1e-8):
        return bool(np.allclose(self.data @ self.data.conj().T, np.eye(self.data.shape[0]), atol=atol))

    def equiv(self, other, rtol=1e-5, atol=1e-8):
        """Equal up to a global phase."""
        a, b = self.data, _as_matrix(other)
        if a.shape != b.shape:
            return False
        k = np.argmax(np.abs(b))
        if abs(b.flat[k]) < atol:
            return bool(np.allclose(a, b, atol=atol))
        ph = a.flat[k] / b.flat[k]
        return bool(np.isclose(abs(ph), 1, atol=atol) and np.allclose(a, ph * b, rtol=rtol, atol=atol))


class Pauli:
    """A Pauli string such as ``Pauli('XZ')`` (qubit 0 is the rightmost letter)."""

    def __init__(self, label: str):
        phase = 1
        for pre, f in (("-i", -1j), ("i", 1j), ("-", -1)):
            if label.startswith(pre):
                label, phase = label[len(pre):], f
                break
        if not label or any(ch not in PAULI for ch in label):
            raise QiskitError(f"Pauli labels use I, X, Y and Z (got {label!r}).")
        self.label, self.phase_factor = label, phase
        self.num_qubits = len(label)

    def to_matrix(self):
        m = np.array([[1]], dtype=complex)
        for ch in self.label:
            m = np.kron(m, PAULI[ch])
        return self.phase_factor * m

    def __repr__(self):
        return f"Pauli('{self.label}')"

    def __str__(self):
        return self.label


class SparsePauliOp:
    """A weighted sum of Pauli strings: ``SparsePauliOp(['ZZ', 'XI'], coeffs=[1, 0.5])`` or ``.from_list([...])``."""

    def __init__(self, data, coeffs=None):
        if isinstance(data, SparsePauliOp):
            self.paulis, self.coeffs = list(data.paulis), data.coeffs.copy()
            return
        labels = [data] if isinstance(data, (str, Pauli)) else list(data)
        self.paulis = [str(p) for p in labels]
        self.coeffs = np.ones(len(self.paulis), dtype=complex) if coeffs is None else np.asarray(coeffs, dtype=complex)
        widths = {len(p) for p in self.paulis}
        if len(widths) != 1:
            raise QiskitError("All Pauli strings in a SparsePauliOp need the same number of qubits.")
        for p in self.paulis:
            Pauli(p)
        self.num_qubits = widths.pop()

    @classmethod
    def from_list(cls, obj, num_qubits=None):
        obj = list(obj)
        return cls([p for p, _ in obj], [c for _, c in obj])

    @classmethod
    def from_sparse_list(cls, obj, num_qubits):
        labels, coeffs = [], []
        for paulis, qubits, c in obj:
            lab = ["I"] * num_qubits
            for p, q in zip(paulis, qubits):
                lab[num_qubits - 1 - q] = p
            labels.append("".join(lab))
            coeffs.append(c)
        return cls(labels, coeffs)

    def to_matrix(self, sparse=False):
        dim = 2**self.num_qubits
        m = np.zeros((dim, dim), dtype=complex)
        for p, c in zip(self.paulis, self.coeffs):
            m += c * Pauli(p).to_matrix()
        return m

    def to_list(self):
        return list(zip(self.paulis, self.coeffs))

    def simplify(self, atol=1e-8):
        merged = {}
        for p, c in zip(self.paulis, self.coeffs):
            merged[p] = merged.get(p, 0) + c
        items = [(p, c) for p, c in merged.items() if abs(c) > atol] or [("I" * self.num_qubits, 0)]
        return SparsePauliOp.from_list(items)

    def __add__(self, other):
        other = other if isinstance(other, SparsePauliOp) else SparsePauliOp(other)
        return SparsePauliOp(self.paulis + other.paulis, np.concatenate([self.coeffs, other.coeffs]))

    def __mul__(self, c): return SparsePauliOp(self.paulis, self.coeffs * c)
    __rmul__ = __mul__
    def __sub__(self, other): return self + (-1) * other

    def __len__(self):
        return len(self.paulis)

    def __repr__(self):
        coeffs = np.array2string(self.coeffs, separator=", ", prefix="              coeffs=")
        return f"SparsePauliOp({self.paulis},\n              coeffs={coeffs})"


class Kraus:
    """A quantum channel in Kraus form: ``Kraus([A0, A1, ...])`` with sum of A_k† A_k = I."""

    def __init__(self, ops):
        self.data = [np.asarray(_as_matrix(a), dtype=complex) for a in ops]
        total = sum(a.conj().T @ a for a in self.data)
        self.num_qubits = _num_qubits(self.data[0].shape[0])
        self._tp = bool(np.allclose(total, np.eye(total.shape[0]), atol=1e-8))

    def is_tp(self):
        return self._tp

    def is_cptp(self):
        return self._tp

    def __repr__(self):
        return f"Kraus with {len(self.data)} operator(s) on {self.num_qubits} qubit(s)"


class DensityMatrix:
    """A (possibly mixed) state as a matrix rho."""

    def __init__(self, data, dims=None):
        if isinstance(data, QuantumCircuit):
            psi = _circuit_state(data)
            self.data = np.outer(psi, psi.conj())
        elif isinstance(data, Statevector):
            self.data = np.outer(data.data, data.data.conj())
        elif isinstance(data, DensityMatrix):
            self.data = data.data.copy()
        else:
            arr = np.asarray(data, dtype=complex)
            self.data = np.outer(arr, arr.conj()) if arr.ndim == 1 else arr
        self.num_qubits = _num_qubits(self.data.shape[0])

    @classmethod
    def from_label(cls, label):
        return cls(Statevector.from_label(label))

    @classmethod
    def from_instruction(cls, qc):
        return cls(qc)

    def dims(self):
        return (2,) * self.num_qubits

    def __repr__(self):
        return _fmt_array("DensityMatrix", self.data, f"dims={self.dims()}")

    def __array__(self, dtype=None, copy=None):
        return np.asarray(self.data, dtype=dtype)

    def __eq__(self, other):
        return isinstance(other, DensityMatrix) and np.allclose(self.data, other.data, atol=1e-8)

    def __add__(self, other): return DensityMatrix(self.data + other.data)
    def __mul__(self, c): return DensityMatrix(self.data * c)
    __rmul__ = __mul__

    def trace(self):
        return complex(np.trace(self.data))

    def purity(self):
        return complex(np.trace(self.data @ self.data))

    def is_valid(self, atol=1e-8):
        herm = np.allclose(self.data, self.data.conj().T, atol=atol)
        return bool(herm and np.isclose(np.trace(self.data), 1, atol=atol) and np.linalg.eigvalsh(self.data).min() > -atol)

    def probabilities(self, qargs=None, decimals=None):
        p = _marginal(np.real(np.diag(self.data)), qargs, self.num_qubits)
        return np.round(p, decimals) if decimals is not None else p

    def probabilities_dict(self, qargs=None, decimals=None):
        return _probs_dict(self.probabilities(qargs), decimals)

    def sample_counts(self, shots, qargs=None):
        return Statevector(np.sqrt(np.clip(self.probabilities(qargs), 0, None))).sample_counts(shots)

    def evolve(self, other, qargs=None):
        n = self.num_qubits
        if isinstance(other, Kraus):
            ops = [a if qargs is None else embed(a, list(qargs), n) for a in other.data]
            return DensityMatrix(sum(a @ self.data @ a.conj().T for a in ops))
        if isinstance(other, QuantumCircuit) and qargs is not None:
            other = QuantumCircuit(n).compose(other, qargs)
            qargs = None
        m = _qargs_matrix(other, qargs, n)
        return DensityMatrix(m @ self.data @ m.conj().T)

    def tensor(self, other): return DensityMatrix(np.kron(self.data, other.data))
    def expand(self, other): return DensityMatrix(np.kron(other.data, self.data))

    def expectation_value(self, oper, qargs=None):
        return complex(np.trace(_qargs_matrix(oper, qargs, self.num_qubits) @ self.data))

    def to_statevector(self, atol=1e-8):
        vals, vecs = np.linalg.eigh(self.data)
        if not np.isclose(vals[-1], 1, atol=atol):
            raise QiskitError("Density matrix is not a pure state.")
        return Statevector(vecs[:, -1])

    def draw(self, output="text", **_):
        return TextDrawing(repr(self))


def partial_trace(state, qargs):
    """Trace out the qubits in `qargs`, leaving a DensityMatrix of the rest."""
    rho = state.data if isinstance(state, DensityMatrix) else DensityMatrix(state).data
    n = _num_qubits(rho.shape[0])
    t = rho.reshape([2] * (2 * n))
    gone = sorted(qargs, reverse=True)
    m = n
    for q in gone:
        ax = m - 1 - q
        t = np.trace(t, axis1=ax, axis2=ax + m)
        m -= 1
    return DensityMatrix(t.reshape(2**m, 2**m))


def state_fidelity(a, b, validate=True):
    if isinstance(a, Statevector) and isinstance(b, Statevector):
        return float(abs(np.vdot(a.data, b.data)) ** 2)
    if isinstance(a, Statevector):
        a, b = b, a
    if isinstance(b, Statevector):
        rho = a.data if isinstance(a, DensityMatrix) else DensityMatrix(a).data
        return float(np.real(np.vdot(b.data, rho @ b.data)))
    ra = a.data if isinstance(a, DensityMatrix) else DensityMatrix(a).data
    rb = b.data if isinstance(b, DensityMatrix) else DensityMatrix(b).data
    vals, vecs = np.linalg.eigh(ra)
    sq = vecs @ np.diag(np.sqrt(np.clip(vals, 0, None))) @ vecs.conj().T
    inner = np.linalg.eigvalsh(sq @ rb @ sq)
    return float(np.sum(np.sqrt(np.clip(inner, 0, None))) ** 2)


# ---------------------------------------------------------------------------
# Primitives
# ---------------------------------------------------------------------------

class BitArray:
    """Shots for one classical register: ``get_counts()``, ``get_bitstrings()``, ``num_shots``."""

    def __init__(self, strings: list[str], num_bits: int):
        self._strings, self.num_bits = strings, num_bits

    @property
    def num_shots(self):
        return len(self._strings)

    def get_counts(self):
        out = Counts()
        for s in sorted(set(self._strings)):
            out[s] = self._strings.count(s)
        return out

    def get_int_counts(self):
        return {int(k, 2): v for k, v in self.get_counts().items()}

    def get_bitstrings(self):
        return list(self._strings)

    def __repr__(self):
        return f"BitArray(<shape=(), num_shots={self.num_shots}, num_bits={self.num_bits}>)"


class DataBin:
    def __init__(self, **fields):
        self.__dict__.update(fields)
        self._fields = list(fields)

    def keys(self):
        return list(self._fields)

    def __getitem__(self, k):
        return getattr(self, k)

    def __repr__(self):
        return "DataBin(" + ", ".join(f"{k}={getattr(self, k)!r}" for k in self._fields) + ")"


class PubResult:
    def __init__(self, data, metadata=None):
        self.data, self.metadata = data, metadata or {}

    def __repr__(self):
        return f"PubResult(data={self.data!r})"


class PrimitiveResult(list):
    def __repr__(self):
        return "PrimitiveResult([" + ", ".join(map(repr, self)) + "])"


class Job:
    def __init__(self, result):
        self._result = result

    def result(self):
        return self._result

    def status(self):
        return "DONE"

    def done(self):
        return True


def _pub_circuit(pub):
    if isinstance(pub, QuantumCircuit):
        return pub
    if isinstance(pub, (tuple, list)) and pub and isinstance(pub[0], QuantumCircuit):
        if len(pub) > 1 and pub[1] is not None and len(pub[1]):
            raise QiskitError("Parameter values aren't supported by the in-browser Qiskit; build the circuit with numbers.")
        return pub[0]
    raise QiskitError("A Sampler pub is a circuit, or a tuple (circuit,).")


class StatevectorSampler:
    """Samples measured circuits from their exact final state (like Qiskit's StatevectorSampler)."""

    def __init__(self, *, default_shots=1024, seed=None):
        self.default_shots, self.seed = default_shots, seed

    def run(self, pubs, *, shots=None):
        rng = self.seed if isinstance(self.seed, np.random.Generator) else np.random.default_rng(self.seed)
        results = PrimitiveResult()
        for pub in pubs:
            qc = _pub_circuit(pub)
            n_shots = shots or (pub[2] if isinstance(pub, (tuple, list)) and len(pub) > 2 else None) or self.default_shots
            results.append(self._run_one(qc, int(n_shots), rng))
        return Job(results)

    @staticmethod
    def _run_one(qc, shots, rng):
        measured = {}
        for ins in qc.data:
            if ins.name == "measure":
                measured[ins.clbits[0]] = ins.qubits[0]
            elif ins.name != "barrier" and any(q in measured.values() for q in ins.qubits):
                raise QiskitError("The in-browser sampler needs every measurement at the end of the circuit "
                                  "(no gates on a qubit after it's measured).")
        if not measured:
            raise QiskitError("This circuit has no measurements, so the Sampler has nothing to return. "
                              "Add qc.measure_all().")
        gates = qc.copy()
        gates.data = [i for i in qc.data if i.name != "measure"]
        psi = _circuit_state(gates)
        draws = _sample(np.abs(psi) ** 2, shots, rng)
        fields, start = {}, 0
        for reg in qc.cregs:
            strings = []
            for k in draws.tolist():
                bits = ["0"] * reg.size
                for j in range(reg.size):
                    q = measured.get(start + j)
                    if q is not None and (k >> q) & 1:
                        bits[reg.size - 1 - j] = "1"
                strings.append("".join(bits))
            fields[reg.name] = BitArray(strings, reg.size)
            start += reg.size
        return PubResult(DataBin(**fields), {"shots": shots})


class StatevectorEstimator:
    """Exact expectation values <psi|H|psi> (like Qiskit's StatevectorEstimator): pubs are (circuit, observable)."""

    def __init__(self, *, default_precision=0.0, seed=None):
        self.default_precision, self.seed = default_precision, seed

    def run(self, pubs, *, precision=None):
        results = PrimitiveResult()
        for pub in pubs:
            if not isinstance(pub, (tuple, list)) or len(pub) < 2:
                raise QiskitError("An Estimator pub is a tuple (circuit, observable).")
            qc, obs = pub[0], pub[1]
            if len(pub) > 2 and pub[2] is not None and len(pub[2]):
                raise QiskitError("Parameter values aren't supported by the in-browser Qiskit; build the circuit with numbers.")
            psi = Statevector(qc.remove_final_measurements(inplace=False))
            if isinstance(obs, (list, tuple)):
                evs = np.array([psi.expectation_value(o).real for o in obs])
            else:
                evs = np.float64(psi.expectation_value(obs).real)
            results.append(PubResult(DataBin(evs=evs, stds=np.zeros_like(evs)), {"precision": precision or 0.0}))
        return Job(results)
