# %% Step 1
# Gates are unitary: U U^dagger = I, so every gate can be undone.
import numpy as np
from qiskit import QuantumCircuit
from qiskit.quantum_info import Operator

qc = QuantumCircuit(1)
qc.h(0)
qc.t(0)
U = Operator(qc)
print("unitary?", U.is_unitary())
print("U followed by U-dagger is the identity?", np.allclose((U.adjoint() @ U).data, np.eye(2)))

# %% Step 2
# The matrices of X, Z and H, straight from Qiskit.
import numpy as np
from qiskit import QuantumCircuit
from qiskit.quantum_info import Operator

for gate in ("x", "z", "h"):
    qc = QuantumCircuit(1)
    getattr(qc, gate)(0)
    print(gate.upper(), "=\n", np.round(Operator(qc).data, 3), "\n")

# %% Step 3
# RY(theta)|0> is measured as 1 with probability sin^2(theta/2). Change theta.
from math import pi, sin
from qiskit import QuantumCircuit
from qiskit.quantum_info import Statevector

theta = pi / 3
qc = QuantumCircuit(1)
qc.ry(theta, 0)
print("simulated Pr(1):", round(Statevector(qc).probabilities()[1], 6))
print("sin^2(theta/2): ", round(sin(theta / 2) ** 2, 6))

# %% Step 4
# HZH = X: a Z between two Hadamards acts as a bit flip.
from qiskit import QuantumCircuit
from qiskit.quantum_info import Operator, Statevector

hzh = QuantumCircuit(1)
hzh.h(0); hzh.z(0); hzh.h(0)
x = QuantumCircuit(1)
x.x(0)

print(hzh)
print("HZH equals X?", Operator(hzh).equiv(Operator(x)))
print("H, Z, H on |0> gives:", Statevector(hzh).probabilities_dict())

# %% Step 5
# Qubit 0 is the top line of a drawing and the rightmost bit of a result.
from qiskit import QuantumCircuit
from qiskit.primitives import StatevectorSampler

qc = QuantumCircuit(2)
qc.x(1)
qc.measure_all()
print(qc)
print(StatevectorSampler().run([qc], shots=100).result()[0].data.meas.get_counts())   # {'10': 100}
