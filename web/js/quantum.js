// A small statevector simulator, standing in for Qiskit in the browser.
//
// Ordering follows Qiskit: qubit 0 is the least significant bit, so in a bitstring like "01" qubit 0 is the
// rightmost character. Ops use the content's format: ["h", 0], ["cx", control, target], and for rotations the
// angle comes first, like Qiskit's qc.ry(theta, q): ["ry", theta, q].

const SQRT1_2 = Math.SQRT1_2;

// ---------------------------------------------------------------------------
// Complex numbers ({re, im})
// ---------------------------------------------------------------------------

export const C = {
  of: (re, im = 0) => ({ re, im }),
  add: (a, b) => ({ re: a.re + b.re, im: a.im + b.im }),
  sub: (a, b) => ({ re: a.re - b.re, im: a.im - b.im }),
  mul: (a, b) => ({ re: a.re * b.re - a.im * b.im, im: a.re * b.im + a.im * b.re }),
  scale: (a, k) => ({ re: a.re * k, im: a.im * k }),
  conj: (a) => ({ re: a.re, im: -a.im }),
  abs2: (a) => a.re * a.re + a.im * a.im,
  abs: (a) => Math.hypot(a.re, a.im),
  exp: (theta) => ({ re: Math.cos(theta), im: Math.sin(theta) }), // e^{i theta}
};

// 2x2 gate matrices as [[a, b], [c, d]] of complex numbers.
const m = (a, b, c, d) => [[a, b], [c, d]];
const r = (x) => C.of(x);
const i = (x) => C.of(0, x);

export function gateMatrix(name, angle = 0) {
  switch (name) {
    case "x": return m(r(0), r(1), r(1), r(0));
    case "y": return m(r(0), i(-1), i(1), r(0));
    case "z": return m(r(1), r(0), r(0), r(-1));
    case "h": return m(r(SQRT1_2), r(SQRT1_2), r(SQRT1_2), r(-SQRT1_2));
    case "s": return m(r(1), r(0), r(0), i(1));
    case "sdg": return m(r(1), r(0), r(0), i(-1));
    case "t": return m(r(1), r(0), r(0), C.exp(Math.PI / 4));
    case "tdg": return m(r(1), r(0), r(0), C.exp(-Math.PI / 4));
    case "id": return m(r(1), r(0), r(0), r(1));
    case "rx": return m(r(Math.cos(angle / 2)), i(-Math.sin(angle / 2)), i(-Math.sin(angle / 2)), r(Math.cos(angle / 2)));
    case "ry": return m(r(Math.cos(angle / 2)), r(-Math.sin(angle / 2)), r(Math.sin(angle / 2)), r(Math.cos(angle / 2)));
    case "rz": return m(C.exp(-angle / 2), r(0), r(0), C.exp(angle / 2));
    case "p": return m(r(1), r(0), r(0), C.exp(angle));
    default: throw new Error(`Unknown gate ${name}`);
  }
}

const ONE_QUBIT = new Set(["x", "y", "z", "h", "s", "sdg", "t", "tdg", "id"]);
const ROTATIONS = new Set(["rx", "ry", "rz", "p"]);
const CONTROLLED = { cx: "x", cy: "y", cz: "z", ch: "h" };

// ---------------------------------------------------------------------------
// Statevector
// ---------------------------------------------------------------------------

export class State {
  constructor(qubits, amplitudes = null) {
    this.n = qubits;
    const dim = 1 << qubits;
    this.re = new Float64Array(dim);
    this.im = new Float64Array(dim);
    if (amplitudes) {
      amplitudes.forEach((a, k) => { this.re[k] = a.re ?? a; this.im[k] = a.im ?? 0; });
    } else {
      this.re[0] = 1;
    }
  }

  clone() {
    const s = new State(this.n);
    s.re.set(this.re);
    s.im.set(this.im);
    return s;
  }

  get dim() { return this.re.length; }

  // Apply a 2x2 matrix to qubit q, only on basis states where every qubit in `controls` is 1.
  applyMatrix(mat, q, controls = []) {
    const bit = 1 << q;
    const cmask = controls.reduce((acc, c) => acc | (1 << c), 0);
    const [[a, b], [c, d]] = mat;
    for (let k = 0; k < this.dim; k++) {
      if (k & bit || (k & cmask) !== cmask) continue;
      const k1 = k | bit;
      const r0 = this.re[k], i0 = this.im[k], r1 = this.re[k1], i1 = this.im[k1];
      this.re[k] = a.re * r0 - a.im * i0 + b.re * r1 - b.im * i1;
      this.im[k] = a.re * i0 + a.im * r0 + b.re * i1 + b.im * r1;
      this.re[k1] = c.re * r0 - c.im * i0 + d.re * r1 - d.im * i1;
      this.im[k1] = c.re * i0 + c.im * r0 + d.re * i1 + d.im * r1;
    }
    return this;
  }

  // apply("h", 0), apply("cx", 0, 1), apply("ry", theta, 0), apply("swap", 0, 1), apply("ccx", 0, 1, 2)
  apply(name, ...args) {
    if (ONE_QUBIT.has(name)) return this.applyMatrix(gateMatrix(name), args[0]);
    if (ROTATIONS.has(name)) return this.applyMatrix(gateMatrix(name, args[0]), args[1]);
    if (name in CONTROLLED) return this.applyMatrix(gateMatrix(CONTROLLED[name]), args[1], [args[0]]);
    if (name === "crz" || name === "cp" || name === "cry" || name === "crx") {
      return this.applyMatrix(gateMatrix(name.slice(1), args[0]), args[2], [args[1]]);
    }
    if (name === "ccx") return this.applyMatrix(gateMatrix("x"), args[2], [args[0], args[1]]);
    if (name === "mcz") { // ["mcz", [controls...], target]: phase -1 when all are 1
      return this.applyMatrix(gateMatrix("z"), args[1], args[0]);
    }
    if (name === "swap") {
      const [a, b] = args;
      this.apply("cx", a, b).apply("cx", b, a).apply("cx", a, b);
      return this;
    }
    if (name === "rzz") { // ["rzz", theta, a, b]: exp(-i theta/2 Z⊗Z)
      const [theta, a, b] = args;
      for (let k = 0; k < this.dim; k++) {
        const parity = ((k >> a) ^ (k >> b)) & 1;
        const ph = C.exp(parity ? theta / 2 : -theta / 2);
        const re = this.re[k], im = this.im[k];
        this.re[k] = re * ph.re - im * ph.im;
        this.im[k] = re * ph.im + im * ph.re;
      }
      return this;
    }
    if (name === "barrier") return this;
    throw new Error(`Unknown gate ${name}`);
  }

  run(ops) {
    for (const [name, ...args] of ops) this.apply(name, ...args);
    return this;
  }

  amplitude(k) { return { re: this.re[k], im: this.im[k] }; }
  amplitudes() { return Array.from({ length: this.dim }, (_, k) => this.amplitude(k)); }
  probabilities() { return Array.from({ length: this.dim }, (_, k) => this.re[k] ** 2 + this.im[k] ** 2); }

  // {"00": p, "01": p, ...} with qubit 0 rightmost, every outcome listed.
  probabilitiesDict() {
    const out = {};
    this.probabilities().forEach((p, k) => { out[bitstring(k, this.n)] = p; });
    return out;
  }

  // Probability that `qubit` reads 1.
  probabilityOfOne(qubit) {
    return this.probabilities().reduce((acc, p, k) => acc + ((k >> qubit) & 1 ? p : 0), 0);
  }

  // <psi| P |psi> for a Pauli string like "ZZI" (Qiskit order: the rightmost letter acts on qubit 0).
  expectation(pauli) {
    const ket = this.clone();
    [...pauli].reverse().forEach((letter, q) => {
      if (letter !== "I") ket.apply(letter.toLowerCase(), q);
    });
    let re = 0;
    for (let k = 0; k < this.dim; k++) re += this.re[k] * ket.re[k] + this.im[k] * ket.im[k];
    return re;
  }

  // Measure everything once (collapsing nothing): one sampled bitstring.
  sample(rand = Math.random) {
    return bitstring(pick(this.probabilities(), rand), this.n);
  }
}

export function bitstring(k, n) {
  return k.toString(2).padStart(n, "0");
}

// [outcome, value] pairs of a {bitstring: value} object in bit order (000, 001, 010, ...). Object.entries would put
// keys that look like whole numbers ("1", "10", "11") before ones with a leading zero ("00", "01").
export function byOutcome(obj) {
  return Object.entries(obj).sort(([a], [b]) => a.length - b.length || (a < b ? -1 : a > b ? 1 : 0));
}

export function outcomes(n) {
  return Array.from({ length: 1 << n }, (_, k) => bitstring(k, n));
}

function pick(probs, rand) {
  let u = rand();
  for (let k = 0; k < probs.length; k++) {
    u -= probs[k];
    if (u < 0) return k;
  }
  return probs.length - 1;
}

// ---------------------------------------------------------------------------
// Circuits, as in ui/walkthroughs.py
// ---------------------------------------------------------------------------

export function runCircuit(qubits, ops) {
  return new State(qubits).run(ops);
}

// Exact outcome probabilities for every bitstring.
export function idealProbabilities(qubits, ops) {
  return runCircuit(qubits, ops).probabilitiesDict();
}

// Like Qiskit's StatevectorSampler: {"00": count, ...} for every outcome, summing to `shots`.
export function sampleCounts(qubits, ops, shots, rand = Math.random) {
  return countsFrom(runCircuit(qubits, ops).probabilities(), qubits, shots, rand);
}

export function countsFrom(probs, qubits, shots, rand = Math.random) {
  const counts = Object.fromEntries(outcomes(qubits).map((o) => [o, 0]));
  for (let s = 0; s < shots; s++) counts[bitstring(pick(probs, rand), qubits)] += 1;
  return counts;
}

// Seeded random numbers (mulberry32), for repeatable runs in tests.
export function seededRandom(seed) {
  let a = seed >>> 0;
  return () => {
    a = (a + 0x6d2b79f5) >>> 0;
    let t = a;
    t = Math.imul(t ^ (t >>> 15), t | 1);
    t ^= t + Math.imul(t ^ (t >>> 7), t | 61);
    return ((t ^ (t >>> 14)) >>> 0) / 4294967296;
  };
}

// ---------------------------------------------------------------------------
// Single-qubit density matrices (for the noise widgets)
// ---------------------------------------------------------------------------

// rho as [[a, b], [c, d]] of complex numbers.
export const Rho = {
  fromState(alpha, beta) {
    return [[C.mul(alpha, C.conj(alpha)), C.mul(alpha, C.conj(beta))], [C.mul(beta, C.conj(alpha)), C.mul(beta, C.conj(beta))]];
  },
  // U rho U†
  apply(rho, U) {
    const mm = (A, B) => [0, 1].map((r_) => [0, 1].map((c_) => C.add(C.mul(A[r_][0], B[0][c_]), C.mul(A[r_][1], B[1][c_]))));
    const dag = (A) => [[C.conj(A[0][0]), C.conj(A[1][0])], [C.conj(A[0][1]), C.conj(A[1][1])]];
    return mm(mm(U, rho), dag(U));
  },
  mix(rhoA, rhoB, p) { // (1-p) A + p B
    return [0, 1].map((r_) => [0, 1].map((c_) => C.add(C.scale(rhoA[r_][c_], 1 - p), C.scale(rhoB[r_][c_], p))));
  },
  // Bloch vector [x, y, z] = [Tr(rho X), Tr(rho Y), Tr(rho Z)] = [2 Re rho10, 2 Im rho10, rho00 - rho11]
  bloch(rho) {
    return [2 * rho[1][0].re, 2 * rho[1][0].im, rho[0][0].re - rho[1][1].re];
  },
  purity(rho) {
    let s = 0;
    for (const r_ of [0, 1]) for (const c_ of [0, 1]) s += C.abs2(rho[r_][c_]);
    return s;
  },
};

// ---------------------------------------------------------------------------
// Optimisation (stands in for SciPy's COBYLA in the VQE and QAOA widgets)
// ---------------------------------------------------------------------------

// Nelder-Mead minimisation. Returns {x, fun, evaluations}.
export function minimize(f, x0, { maxiter = 300, step = 0.5, tol = 1e-8 } = {}) {
  const n = x0.length;
  let simplex = [x0.slice()];
  for (let k = 0; k < n; k++) {
    const x = x0.slice();
    x[k] += step;
    simplex.push(x);
  }
  let values = simplex.map(f);
  let evaluations = values.length;
  for (let iter = 0; iter < maxiter; iter++) {
    const order = values.map((v, k) => k).sort((a, b) => values[a] - values[b]);
    simplex = order.map((k) => simplex[k]);
    values = order.map((k) => values[k]);
    if (Math.abs(values[n] - values[0]) < tol) break;
    const centroid = Array.from({ length: n }, (_, d) => simplex.slice(0, n).reduce((s, x) => s + x[d], 0) / n);
    const along = (t) => centroid.map((c, d) => c + t * (simplex[n][d] - c));
    const xr = along(-1), fr = f(xr); evaluations++;
    if (fr < values[0]) {
      const xe = along(-2), fe = f(xe); evaluations++;
      [simplex[n], values[n]] = fe < fr ? [xe, fe] : [xr, fr];
    } else if (fr < values[n - 1]) {
      [simplex[n], values[n]] = [xr, fr];
    } else {
      const xc = along(fr < values[n] ? -0.5 : 0.5), fc = f(xc); evaluations++;
      if (fc < Math.min(fr, values[n])) {
        [simplex[n], values[n]] = [xc, fc];
      } else {
        for (let k = 1; k <= n; k++) {
          simplex[k] = simplex[k].map((x, d) => simplex[0][d] + 0.5 * (x - simplex[0][d]));
          values[k] = f(simplex[k]); evaluations++;
        }
      }
    }
  }
  const best = values.indexOf(Math.min(...values));
  return { x: simplex[best], fun: values[best], evaluations };
}
