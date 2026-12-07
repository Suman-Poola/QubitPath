# %% Step 1
# Encode alpha|0> + beta|1> as alpha|000> + beta|111>.
from math import pi
from qiskit import QuantumCircuit
from qiskit.quantum_info import Statevector

qc = QuantumCircuit(3)
qc.ry(pi / 3, 0)            # alpha = cos(pi/6), beta = sin(pi/6)
qc.cx(0, 1)
qc.cx(0, 2)
print(Statevector(qc).to_dict())

# %% Step 2
# Syndrome measurement: ancillas 3 and 4 read the parities (0,1) and (1,2). Put the error on another qubit.
from math import pi
from qiskit import QuantumCircuit
from qiskit.primitives import StatevectorSampler

qc = QuantumCircuit(5, 2)
qc.ry(pi / 3, 0); qc.cx(0, 1); qc.cx(0, 2)      # encode
qc.x(1)                                          # the error: a bit flip on qubit 1
qc.cx(0, 3); qc.cx(1, 3)                         # parity of qubits 0 and 1
qc.cx(1, 4); qc.cx(2, 4)                         # parity of qubits 1 and 2
qc.measure([3, 4], [0, 1])
print("syndrome:", StatevectorSampler().run([qc], shots=100).result()[0].data.c.get_counts())

# %% Step 3
# The whole cycle: encode, error, syndrome, correct (as controlled gates), decode.
from math import pi
from qiskit import QuantumCircuit
from qiskit.quantum_info import Statevector, partial_trace, state_fidelity

error_qubit = 2                                  # 0, 1, 2, or None
qc = QuantumCircuit(5)
qc.ry(pi / 3, 0); qc.cx(0, 1); qc.cx(0, 2)
if error_qubit is not None:
    qc.x(error_qubit)
qc.cx(0, 3); qc.cx(1, 3); qc.cx(1, 4); qc.cx(2, 4)
qc.x(4); qc.ccx(3, 4, 0); qc.x(4)                # syndrome 01 -> fix qubit 0
qc.ccx(3, 4, 1)                                  # syndrome 11 -> fix qubit 1
qc.x(3); qc.ccx(3, 4, 2); qc.x(3)                # syndrome 10 -> fix qubit 2
qc.cx(0, 2); qc.cx(0, 1)                         # decode

original = QuantumCircuit(1); original.ry(pi / 3, 0)
recovered = partial_trace(Statevector(qc), [1, 2, 3, 4])
print("fidelity:", round(state_fidelity(recovered, Statevector(original)), 6))

# %% Step 4
# A phase flip (Z) is invisible to the bit-flip syndrome.
from math import pi
from qiskit import QuantumCircuit
from qiskit.quantum_info import Statevector

qc = QuantumCircuit(3)
qc.ry(pi / 3, 0); qc.cx(0, 1); qc.cx(0, 2)
before = Statevector(qc)
qc.z(1)
print("before:            ", before.to_dict())
print("after Z on qubit 1:", Statevector(qc).to_dict())
