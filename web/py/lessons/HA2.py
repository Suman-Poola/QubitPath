# %% Step 1
# A two-qubit state is a product state exactly when its 2x2 amplitude matrix has rank 1.
import numpy as np
from qiskit.quantum_info import Statevector

def is_product(state):
    singular_values = np.linalg.svd(state.data.reshape(2, 2), compute_uv=False)
    return int(np.sum(singular_values > 1e-9)) == 1

bell = Statevector([1, 0, 0, 1]) / np.sqrt(2)
print("|0+> product?", is_product(Statevector.from_label("0+")))
print("Bell state product?", is_product(bell))

# %% Step 2
# The four Bell states: start from phi+ and add Z, X, or both on qubit 0.
from qiskit import QuantumCircuit
from qiskit.quantum_info import Statevector

for name, extra in [("phi+", ""), ("phi-", "z"), ("psi+", "x"), ("psi-", "zx")]:
    qc = QuantumCircuit(2)
    qc.h(0)
    qc.cx(0, 1)
    for gate in extra:
        getattr(qc, gate)(0)
    print(f"{name}:", Statevector(qc).to_dict())

# %% Step 3
# Correlated isn't entangled: after H on both qubits the Bell state stays correlated, the classical mix doesn't.
from qiskit import QuantumCircuit
from qiskit.quantum_info import DensityMatrix

bell = QuantumCircuit(2); bell.h(0); bell.cx(0, 1)
classical = 0.5 * DensityMatrix.from_label("00") + 0.5 * DensityMatrix.from_label("11")
hh = QuantumCircuit(2); hh.h([0, 1])

print("Bell, then H on both:     ", DensityMatrix(bell).evolve(hh).probabilities_dict(decimals=3))
print("Classical, then H on both:", classical.evolve(hh).probabilities_dict(decimals=3))
