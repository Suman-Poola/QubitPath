# %% Step 1
# Max-cut by brute force on the 4-node ring 0-1-2-3-0.
from itertools import product

edges = [(0, 1), (1, 2), (2, 3), (3, 0)]

def cut_value(bits):                     # bits[-1 - i] is node i (Qiskit order)
    return sum(bits[-1 - i] != bits[-1 - j] for i, j in edges)

best = max(("".join(b) for b in product("01", repeat=4)), key=cut_value)
print("a maximum cut:", best, "with value", cut_value(best))

# %% Step 2
# Each edge gives a term (1/2) Z_i Z_j; the cut value is -(<H_C> + offset).
from qiskit.quantum_info import SparsePauliOp, Statevector

edges, n = [(0, 1), (1, 2), (2, 3), (3, 0)], 4
H_C = SparsePauliOp.from_sparse_list([("ZZ", [i, j], 0.5) for i, j in edges], num_qubits=n)
offset = -len(edges) / 2
for bits in ("0000", "0101", "0011"):
    energy = Statevector.from_label(bits).expectation_value(H_C).real
    print(bits, "cut value =", -(energy + offset))

# %% Step 4
# QAOA with p = 1 on the ring: a grid search over gamma and beta. Try a finer grid.
import numpy as np
from qiskit import QuantumCircuit
from qiskit.quantum_info import Statevector

edges, n = [(0, 1), (1, 2), (2, 3), (3, 0)], 4

def qaoa(gamma, beta):
    qc = QuantumCircuit(n)
    qc.h(range(n))
    for i, j in edges:
        qc.rzz(gamma, i, j)              # exp(-i gamma (1/2) Z_i Z_j)
    qc.rx(2 * beta, range(n))            # the mixer exp(-i beta X)
    return qc

def expected_cut(gamma, beta):
    probs = Statevector(qaoa(gamma, beta)).probabilities_dict()
    return sum(p * sum(b[-1 - i] != b[-1 - j] for i, j in edges) for b, p in probs.items())

grid = np.linspace(0, np.pi, 25)
gamma, beta = max(((g, b) for g in grid for b in grid), key=lambda gb: expected_cut(*gb))
print(f"best gamma = {gamma:.3f}, beta = {beta:.3f}")
print(f"expected cut = {expected_cut(gamma, beta):.3f} of 4 (ratio {expected_cut(gamma, beta) / 4:.3f})")

# %% Step 5
# Sample a good QAOA circuit and keep the most likely bitstrings.
import numpy as np
from qiskit import QuantumCircuit
from qiskit.primitives import StatevectorSampler

edges, n = [(0, 1), (1, 2), (2, 3), (3, 0)], 4
gamma, beta = np.pi / 2, np.pi / 8

qc = QuantumCircuit(n)
qc.h(range(n))
for i, j in edges:
    qc.rzz(gamma, i, j)
qc.rx(2 * beta, range(n))
qc.measure_all()

counts = StatevectorSampler().run([qc], shots=1000).result()[0].data.meas.get_counts()
top = sorted(counts.items(), key=lambda kv: -kv[1])[:4]
for bits, c in top:
    print(bits, c, "cut =", sum(bits[-1 - i] != bits[-1 - j] for i, j in edges))
