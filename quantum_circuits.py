"""
quantum_circuits.py
===================
Construction of the *actual* Qiskit circuits used by the BB84 simulator.

Encoding convention (Alice)
---------------------------
Z basis (rectilinear) :  bit 0 -> |0>,  bit 1 -> X|0> = |1>
X basis (diagonal)    :  bit 0 -> H|0> = |+>,  bit 1 -> H X|0> = |->

Measurement convention (Bob / Eve)
----------------------------------
Z basis : measure directly.
X basis : apply a Hadamard *before* the computational-basis measurement,
          i.e. measure in the Hadamard (X) basis.

Eve (intercept-and-resend)
--------------------------
Eve is implemented inside a single circuit using a real mid-circuit
measurement followed by a classically-conditioned re-preparation of the
qubit.  This is a genuine quantum description: the outcome of Eve's
measurement is stored in a classical register and the replacement state is
prepared conditionally on that outcome.
"""

from __future__ import annotations

import os
from typing import Optional

from qiskit import QuantumCircuit, QuantumRegister, ClassicalRegister

from config import BASIS_Z, BASIS_X


# ---------------------------------------------------------------------------
# Gate level helpers
# ---------------------------------------------------------------------------
def apply_encoding(qc: QuantumCircuit, bit: int, basis: str, qubit: int = 0) -> None:
    """Apply Alice's encoding gates for ``bit`` in ``basis`` to ``qubit``."""
    if basis == BASIS_Z:
        if int(bit) == 1:
            qc.x(qubit)
    elif basis == BASIS_X:
        if int(bit) == 1:
            qc.x(qubit)
        qc.h(qubit)
    else:
        raise ValueError(f"Unknown basis: {basis!r}")


def apply_measurement_basis(qc: QuantumCircuit, basis: str, qubit: int = 0) -> None:
    """Rotate into the measurement basis (Hadamard for X basis)."""
    if basis == BASIS_Z:
        return
    if basis == BASIS_X:
        qc.h(qubit)
        return
    raise ValueError(f"Unknown basis: {basis!r}")


# ---------------------------------------------------------------------------
# Circuits used for teaching / visualisation
# ---------------------------------------------------------------------------
def build_state_preparation_circuit(bit: int, basis: str) -> QuantumCircuit:
    """Return Alice's state-preparation circuit (no measurement)."""
    qc = QuantumCircuit(1, name=f"prep_{basis}{bit}")
    apply_encoding(qc, bit, basis, 0)
    return qc


def build_measurement_circuit(bit: int, prepare_basis: str, measure_basis: str) -> QuantumCircuit:
    """Return a 1-qubit circuit: prepare a state then measure in a basis.

    Used to build measurement histograms and to demonstrate measurement
    disturbance (e.g. a Z-state measured in the X basis gives 50/50).
    """
    qc = QuantumCircuit(1, 1, name=f"m_{prepare_basis}{bit}_{measure_basis}")
    apply_encoding(qc, bit, prepare_basis, 0)
    apply_measurement_basis(qc, measure_basis, 0)
    qc.measure(0, 0)
    return qc


def build_all_four_states() -> list[QuantumCircuit]:
    """The four BB84 states: Z0, Z1, X0, X1 (used on the fundamentals page)."""
    circuits = []
    for basis in (BASIS_Z, BASIS_X):
        for bit in (0, 1):
            circuits.append(build_state_preparation_circuit(bit, basis))
    return circuits


# ---------------------------------------------------------------------------
# The full transmission circuit (Alice -> [Eve] -> Bob)
# ---------------------------------------------------------------------------
def build_transmission_circuit(
    alice_bit: int,
    alice_basis: str,
    bob_basis: str,
    eve_basis: Optional[str] = None,
) -> QuantumCircuit:
    """Build the complete 1-qubit transmission circuit for one shot.

    If ``eve_basis`` is ``None`` the circuit contains only Alice's
    preparation followed by Bob's measurement.  Otherwise Eve performs an
    intercept-and-resend: she measures in ``eve_basis``, resets the qubit
    and re-prepares the state implied by her measurement outcome before the
    qubit continues to Bob.

    The circuit is designed to be executed with a **single shot**, i.e. one
    physical transmission per qubit.
    """
    q = QuantumRegister(1, "q")
    c_bob = ClassicalRegister(1, "bob")
    registers: list = [q]

    c_eve = None
    if eve_basis is not None:
        c_eve = ClassicalRegister(1, "eve")
        registers.append(c_eve)
    registers.append(c_bob)

    qc = QuantumCircuit(*registers, name=f"tx_{alice_basis}{alice_bit}_{bob_basis}")

    # --- Alice prepares the qubit --------------------------------------
    apply_encoding(qc, alice_bit, alice_basis, 0)
    qc.barrier()

    # --- Eve intercept-and-resend --------------------------------------
    if eve_basis is not None:
        apply_measurement_basis(qc, eve_basis, 0)     # rotate to Eve's basis
        qc.measure(0, c_eve[0])                        # real measurement
        qc.reset(0)                                    # collapse + reset
        if eve_basis == BASIS_Z:
            with qc.if_test((c_eve, 1)):               # resend |1> if she saw 1
                qc.x(0)
        else:  # BASIS_X
            with qc.if_test((c_eve, 1)):               # resend |-> if she saw 1
                qc.x(0)
            qc.h(0)                                    # resend |+> / |->
        qc.barrier()

    # --- Bob measures in his own basis ---------------------------------
    apply_measurement_basis(qc, bob_basis, 0)
    qc.measure(0, c_bob[0])
    return qc


# ---------------------------------------------------------------------------
# Drawing helper
# ---------------------------------------------------------------------------
def draw_circuit(circuit: QuantumCircuit, path: str, style: Optional[dict] = None) -> Optional[str]:
    """Save a Matplotlib PNG of ``circuit`` to ``path``.

    Returns the path on success, or ``None`` if Matplotlib drawing is not
    available (e.g. missing optional dependency).
    """
    try:
        os.makedirs(os.path.dirname(os.path.abspath(path)), exist_ok=True)
        fig = circuit.draw(output="mpl", style=style)
        fig.savefig(path, dpi=130, bbox_inches="tight")
        try:
            import matplotlib.pyplot as plt  # local import to keep import cost low
            plt.close(fig)
        except Exception:
            pass
        return path
    except Exception:
        return None
