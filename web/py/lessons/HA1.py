# %% Step 1
# n bits have 2**n classical states. Change n.
from itertools import product

n = 3
states = ["".join(bits) for bits in product("01", repeat=n)]
print(f"{len(states)} states:", states)

# %% Step 2
# Tensor products: |0> (x) |+> = (|00> + |01>)/sqrt(2).
from qiskit.quantum_info import Statevector

zero, plus = Statevector.from_label("0"), Statevector.from_label("+")
product_state = zero.tensor(plus)            # zero on qubit 1, plus on qubit 0
print(product_state.to_dict())
print("same as from_label('0+')?", product_state.equiv(Statevector.from_label("0+")))

# %% Step 3
# Flip one qubit of three and read the result string (qubit 0 is rightmost).
from qiskit import QuantumCircuit
from qiskit.primitives import StatevectorSampler

for q in range(3):
    qc = QuantumCircuit(3)
    qc.x(q)
    qc.measure_all()
    counts = StatevectorSampler().run([qc], shots=10).result()[0].data.meas.get_counts()
    print(f"X on qubit {q}:", counts)
