# %% Step 1
# A pure state's density matrix |psi><psi| has one eigenvalue 1 and the rest 0.
import numpy as np
from qiskit.quantum_info import DensityMatrix

rho = DensityMatrix.from_label("+")
print(rho)
print("trace:", round(rho.trace().real, 6), " eigenvalues:", np.round(np.linalg.eigvalsh(rho.data), 6))

# %% Step 2
# Mixing |0> and |1> half-and-half gives the completely mixed state I/2.
from qiskit.quantum_info import DensityMatrix

mixed = 0.5 * DensityMatrix.from_label("0") + 0.5 * DensityMatrix.from_label("1")
print(mixed)

# %% Step 3
# Purity Tr(rho^2): 1 for pure states, 1/2 for I/2.
from qiskit.quantum_info import DensityMatrix

pure = DensityMatrix.from_label("+")
mixed = 0.5 * DensityMatrix.from_label("0") + 0.5 * DensityMatrix.from_label("1")
print("purity of |+><+|:", round(pure.purity().real, 6))
print("purity of I/2:   ", round(mixed.purity().real, 6))

# %% Step 4
# A channel in Kraus form: dephasing with probability p. Change p, or try another state.
import numpy as np
from qiskit.quantum_info import DensityMatrix, Kraus

p = 0.5
dephasing = Kraus([np.sqrt(1 - p) * np.eye(2), np.sqrt(p) * np.diag([1, -1])])
print("trace preserving?", dephasing.is_tp())

rho = DensityMatrix.from_label("+").evolve(dephasing)
print(rho)
print("purity:", round(rho.purity().real, 4))

# %% Step 5
# Dephasing versus depolarizing on |+>.
import numpy as np
from qiskit.quantum_info import DensityMatrix, Kraus

p = 0.6
X, Y, Z = np.array([[0, 1], [1, 0]]), np.array([[0, -1j], [1j, 0]]), np.diag([1, -1])
dephase = Kraus([np.sqrt(1 - p) * np.eye(2), np.sqrt(p) * Z])
depolarize = Kraus([np.sqrt(1 - 3 * p / 4) * np.eye(2)] + [np.sqrt(p / 4) * P for P in (X, Y, Z)])

for name, channel in [("dephasing", dephase), ("depolarizing", depolarize)]:
    rho = DensityMatrix.from_label("+").evolve(channel)
    print(f"{name:12s} <X> = {rho.expectation_value(X).real:+.3f}  <Z> = {rho.expectation_value(Z).real:+.3f}  "
          f"purity = {rho.purity().real:.3f}")
