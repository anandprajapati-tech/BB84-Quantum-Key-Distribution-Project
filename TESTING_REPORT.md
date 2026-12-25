# Testing Report

**Project:** BB84 Quantum Key Distribution and Eavesdropper Detection Simulator
**Test framework:** pytest 9.2.0
**Python:** 3.11.9 · **Qiskit:** 2.6.3 · **Qiskit Aer:** 0.18.4

---

## 1. How to run the tests

```powershell
cd BB84_Quantum_Key_Distribution_Project
python -m pytest tests -v
```

## 2. Summary of the executed run

| Item | Result |
|------|--------|
| Test files | 8 (+ `conftest.py`) |
| Total tests collected | **56** |
| Passed | **56** |
| Failed | 0 |
| Errors / Skipped | 0 |
| Total wall-clock time | **17.55 s** |

```
============================= 56 passed in 17.55s =============================
```

> These numbers are copied from an actual `pytest tests -v` execution on this
> machine. No test result in this report has been invented.

## 3. Tests per module

| File | Tests | What is verified |
|------|------:|------------------|
| `test_alice.py` | 8 | Random bit/basis generation, length & value ranges, reproducibility with a fixed seed, near-uniform basis distribution, state-preparation circuits. |
| `test_bob.py` | 5 | Independent measurement-basis generation, loss of correlation with Alice's stream, basis comparison, measured-bit extraction. |
| `test_eve.py` | 5 | 0 % / 100 % interception behaviour, empirical interception rate for a requested 50 %, basis assignment only on intercepted qubits. |
| `test_circuits.py` | 10 | Gate-level correctness (Z0/Z1/X0/X1 encodings), **statevector equality** with the four BB84 states, X-before-H ordering, Eve circuits contain two measurements + reset + two classical registers. |
| `test_protocol.py` | 10 | End-to-end physics: zero errors without Eve, ≈50 % sifting ratio, identical keys, **full attack QBER in [20 %, 30 %]**, monotonic QBER trend, 50/50 histogram in a mismatched basis, noise adds errors, CSV export round-trip, all app modules import. |
| `test_qber.py` | 7 | Sample selection size/uniqueness, zero-QBER acceptance, high-QBER rejection, removal of disclosed bits, full-key QBER computation. |
| `test_sifting.py` | 5 | Matching/discarded index computation, sifted-key extraction, ≈50 % ratio over 4000 qubits, length-mismatch error handling. |
| `test_encryption.py` | 6 | Text↔bits round-trip, XOR, encrypt/decrypt round-trip, insufficient-key error, one-time use of the pad. |

## 4. Key physics validations (from the executed run)

| Validation | Requirement | Observed |
|------------|-------------|----------|
| No eavesdropper, ideal channel | All matching-basis measurements agree | ✅ `errors_in_sifted == 0`, QBER = 0.00 % |
| Sifting ratio | ≈ 50 % of transmitted qubits retained | ✅ 0.45 < ratio < 0.55 |
| Full intercept-and-resend | QBER approaches 25 % on a large sample | ✅ 20 % ≤ QBER ≤ 30 % (n = 2000) |
| Partial interception | QBER increases with interception rate | ✅ QBER(0 %) < QBER(50 %) < QBER(100 %) |
| Measurement disturbance | Z-state in X basis ≈ 50/50 | ✅ ratio in (0.45, 0.55) over 2000 shots |
| OTP demonstration | Decryption reproduces the original message | ✅ `decrypted == message` |

## 5. Notes on statistical behaviour

* The **public-sample QBER** is an *estimate*: with a 25 % sample of a 1000-bit
  sifted key the sample size is ~250 bits, giving a standard deviation of a few
  percent. The tests therefore use generous statistical bands and, for the
  "≈ 25 %" check, inspect the **full-key** QBER rather than the sample.
* Because all randomness flows through explicit NumPy generators seeded from the
  experiment seed, every test is deterministic and reproducible.

## 6. Manual / environment verification (not automated by pytest)

| Check | Status |
|-------|--------|
| `python main.py` full suite completes | ✅ |
| `streamlit run app.py` starts on port 8501 | ✅ (see `screenshots/`) |
| Jupyter notebook executes top-to-bottom | ✅ (see `Quantum_BB84_Project.ipynb`) |
| PPTX / DOCX generation scripts run | ✅ |
| PPTX file size below the 10 MB upload limit | ✅ |
