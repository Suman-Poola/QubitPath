# %% Step 1
# A probabilistic state is a column vector of probabilities that sum to 1.
import numpy as np

coin = np.array([3/4, 1/4])   # 0 with probability 3/4, 1 with probability 1/4
print("probabilities:", coin)
print("sum:", coin.sum())

# %% Step 2
# A qubit's state is a unit vector of complex numbers.
import numpy as np
from qiskit.quantum_info import Statevector

ket0 = Statevector([1, 0])
ket1 = Statevector([0, 1])
psi = Statevector([(1 + 2j) / 3, -2 / 3])

for name, state in [("|0>", ket0), ("|1>", ket1), ("psi", psi)]:
    print(name, "norm =", round(float(np.linalg.norm(state.data)), 6))

# %% Step 3
# The course's Qiskit check: build vectors and test them with is_valid().
from math import sqrt
from qiskit.quantum_info import Statevector

u = Statevector([1 / sqrt(2), 1 / sqrt(2)])     # |+>
v = Statevector([(1 + 2j) / 3, -2 / 3])
w = Statevector([1 / 3, 2 / 3])                 # try fixing this one!

print("u valid?", u.is_valid())
print("v valid?", v.is_valid())
print("w valid?", w.is_valid())

# %% Step 4
# Measuring gives outcome k with probability |<k|psi>|^2.
from qiskit.quantum_info import Statevector

psi = Statevector([(1 + 2j) / 3, -2 / 3])
print("exact:", psi.probabilities_dict())        # Pr(0) = 5/9, Pr(1) = 4/9
print("1000 measurements:", psi.sample_counts(1000))
