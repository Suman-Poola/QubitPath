# %% Step 1
# Teleportation, with Bob's corrections as controlled gates. Qubits: 0 = Q, 1 = A, 2 = B.
from math import pi
from qiskit import QuantumCircuit
from qiskit.quantum_info import Statevector, partial_trace, state_fidelity

theta, phi = pi / 3, pi / 4                 # the unknown state alpha|0> + beta|1>: change these
qc = QuantumCircuit(3)
qc.ry(theta, 0); qc.rz(phi, 0)              # prepare Q
qc.h(1); qc.cx(1, 2)                        # the e-bit shared by A and B
qc.cx(0, 1); qc.h(0)                        # Alice's operations
qc.cx(1, 2); qc.cz(0, 2)                    # Bob's corrections (deferred measurement)
print(qc)

original = QuantumCircuit(1); original.ry(theta, 0); original.rz(phi, 0)
bob = partial_trace(Statevector(qc), [0, 1])
print("fidelity of Bob's qubit with the original:", round(state_fidelity(bob, Statevector(original)), 6))

# %% Step 5
# Superdense coding: two classical bits c, d in one qubit. Change c and d.
from qiskit import QuantumCircuit
from qiskit.primitives import StatevectorSampler

c, d = 1, 0
qc = QuantumCircuit(2)                      # qubit 1 = A (Alice), qubit 0 = B (Bob)
qc.h(1); qc.cx(1, 0)                        # the shared e-bit
if d:
    qc.z(1)
if c:
    qc.x(1)
qc.cx(1, 0); qc.h(1)                        # Bob decodes
qc.measure_all()
print("Bob reads:", StatevectorSampler().run([qc], shots=100).result()[0].data.meas.get_counts())
