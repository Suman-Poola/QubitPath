# %% Step 1
# Qiskit's "Hello world": a Bell circuit.
from qiskit import QuantumCircuit

qc = QuantumCircuit(2)
qc.h(0)
qc.cx(0, 1)
qc.draw()

# %% Step 2
# Simulate the circuit's state: (|00> + |11>)/sqrt(2).
from qiskit import QuantumCircuit
from qiskit.quantum_info import Statevector

qc = QuantumCircuit(2)
qc.h(0)
qc.cx(0, 1)
state = Statevector.from_instruction(qc)
print(state)
print(state.probabilities_dict())

# %% Step 3
# Measure and sample with a Sampler primitive.
from qiskit import QuantumCircuit
from qiskit.primitives import StatevectorSampler
from qiskit.visualization import plot_histogram

qc = QuantumCircuit(2)
qc.h(0)
qc.cx(0, 1)
qc.measure_all()

result = StatevectorSampler().run([qc], shots=1000).result()
counts = result[0].data.meas.get_counts()
print(counts)
plot_histogram(counts)
