# %% Step 1
# The variational theorem: any state's energy is at least the lowest eigenvalue.
import numpy as np
from qiskit.quantum_info import SparsePauliOp, Statevector

H = SparsePauliOp.from_list([("ZZ", 1.0), ("XI", 0.5), ("IX", 0.5)])
ground = np.linalg.eigvalsh(H.to_matrix())[0]
for label in ("00", "01", "++", "+-"):
    energy = Statevector.from_label(label).expectation_value(H).real
    print(f"<{label}|H|{label}> = {energy:+.3f}  >=  lambda_0 = {ground:+.3f}")

# %% Step 2
# The hybrid loop: the quantum part estimates the energy, a classical loop updates the parameters.
import numpy as np
from qiskit import QuantumCircuit
from qiskit.primitives import StatevectorEstimator
from qiskit.quantum_info import SparsePauliOp

H = SparsePauliOp.from_list([("ZZ", 1.0), ("XI", 0.5), ("IX", 0.5)])
estimator = StatevectorEstimator()

def ansatz(theta):
    qc = QuantumCircuit(2)
    qc.ry(theta[0], 0); qc.ry(theta[1], 1)
    qc.cx(0, 1)
    qc.ry(theta[2], 0); qc.ry(theta[3], 1)
    return qc

def energy(theta):
    return float(estimator.run([(ansatz(theta), H)]).result()[0].data.evs)

print("energy at theta = 0:", round(energy(np.zeros(4)), 4))

# %% Step 3
# An ansatz is a parameterized circuit: print one with some parameter values.
from qiskit import QuantumCircuit

def ansatz(theta):
    qc = QuantumCircuit(2)
    qc.ry(theta[0], 0); qc.ry(theta[1], 1)
    qc.cx(0, 1)
    qc.ry(theta[2], 0); qc.ry(theta[3], 1)
    return qc

print(ansatz([0.1, 0.2, 0.3, 0.4]))

# %% Step 4
# A mini VQE: minimize <H> with gradient descent (parameter-shift gradients). Try other step sizes or starts.
import numpy as np
from qiskit import QuantumCircuit
from qiskit.primitives import StatevectorEstimator
from qiskit.quantum_info import SparsePauliOp

H = SparsePauliOp.from_list([("ZZ", 1.0), ("XI", 0.5), ("IX", 0.5)])
estimator = StatevectorEstimator()

def ansatz(theta):
    qc = QuantumCircuit(2)
    qc.ry(theta[0], 0); qc.ry(theta[1], 1)
    qc.cx(0, 1)
    qc.ry(theta[2], 0); qc.ry(theta[3], 1)
    return qc

def energy(theta):
    return float(estimator.run([(ansatz(theta), H)]).result()[0].data.evs)

theta, step = np.array([0.5, -0.5, 0.5, -0.5]), 0.3
for it in range(60):
    grad = np.array([(energy(theta + s) - energy(theta - s)) / 2 for s in np.pi / 2 * np.eye(4)])
    theta = theta - step * grad
    if it % 10 == 0:
        print(f"step {it:2d}: energy = {energy(theta):+.5f}")

print("VQE energy:  ", round(energy(theta), 5))
print("exact ground:", round(np.linalg.eigvalsh(H.to_matrix())[0], 5))
