# %% Step 1
# A superposition is a linear combination alpha|0> + beta|1>.
from math import sqrt
from qiskit.quantum_info import Statevector

ket0, ket1 = Statevector.from_label("0"), Statevector.from_label("1")
psi = (1 / sqrt(2)) * ket0 + (1j / sqrt(2)) * ket1
print(psi)
print("valid state?", psi.is_valid())

# %% Step 2
# The Born rule: Pr(0) = |alpha|^2, Pr(1) = |beta|^2. Change the amplitudes and run again.
import numpy as np
from qiskit.quantum_info import Statevector

alpha, beta = 3, 4j                              # any numbers: we normalize below
amps = np.array([alpha, beta], dtype=complex)
amps = amps / np.linalg.norm(amps)
psi = Statevector(amps)
print("normalized amplitudes:", np.round(psi.data, 4))
print("Pr(0), Pr(1):", np.round(psi.probabilities(), 4))

# %% Step 3
# |+> and |-> look the same in the standard basis, until you apply H.
from qiskit import QuantumCircuit
from qiskit.primitives import StatevectorSampler

plus = QuantumCircuit(1); plus.h(0)
minus = QuantumCircuit(1); minus.x(0); minus.h(0)

for name, qc in [("|+>", plus), ("|->", minus)]:
    for extra_h in (False, True):
        c = qc.copy()
        if extra_h:
            c.h(0)
        c.measure_all()
        counts = StatevectorSampler().run([c], shots=1000).result()[0].data.meas.get_counts()
        print(f"{name}{' then H' if extra_h else ''}: {counts}")

# %% Step 4
# More shots, smaller fluctuations: compare runs at 10, 100 and 1000 shots.
from qiskit import QuantumCircuit
from qiskit.primitives import StatevectorSampler
from qiskit.visualization import plot_histogram

qc = QuantumCircuit(1)
qc.h(0)
qc.measure_all()

sampler = StatevectorSampler()
for shots in (10, 100, 1000):
    fractions = [sampler.run([qc], shots=shots).result()[0].data.meas.get_counts().get("1", 0) / shots
                 for _ in range(5)]
    print(f"{shots:5d} shots: fraction of 1 in five runs = {[round(f, 2) for f in fractions]}")

counts = sampler.run([qc], shots=1000).result()[0].data.meas.get_counts()
plot_histogram(counts)
