# %% Step 1
# The query model: count how many times we ask the oracle.
calls = 0

def f(x):
    global calls
    calls += 1
    return x % 3 == 0          # the hidden function

answers = [f(x) for x in range(8)]
print("answers:", answers)
print("queries used:", calls)

# %% Step 2
# Deutsch-Jozsa on 3 input bits with one query. Try other oracles.
from qiskit import QuantumCircuit
from qiskit.quantum_info import Statevector

n = 3
def oracle(qc):
    qc.cx(0, n)                # balanced: f(x) = x0 XOR x1
    qc.cx(1, n)

qc = QuantumCircuit(n + 1)
qc.x(n); qc.h(range(n + 1))
oracle(qc)
qc.h(range(n))
p_zero = Statevector(qc).probabilities(qargs=list(range(n)))[0]
print("Pr(all inputs measure 0) =", round(p_zero, 6), "->", "constant" if p_zero > 0.999 else "balanced")

# %% Step 4
# Grover on 2 qubits: one iteration finds the marked item. Change `marked`.
from qiskit import QuantumCircuit
from qiskit.primitives import StatevectorSampler

marked = "10"
qc = QuantumCircuit(2)
qc.h([0, 1])
flip = [q for q in range(2) if marked[1 - q] == "0"]   # oracle: phase-flip |marked>
if flip: qc.x(flip)
qc.cz(0, 1)
if flip: qc.x(flip)
qc.h([0, 1]); qc.x([0, 1]); qc.cz(0, 1); qc.x([0, 1]); qc.h([0, 1])   # diffusion
qc.measure_all()
print(StatevectorSampler().run([qc], shots=1000).result()[0].data.meas.get_counts())
