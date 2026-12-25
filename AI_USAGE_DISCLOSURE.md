# AI Usage Disclosure

**Project:** BB84 Quantum Key Distribution and Eavesdropper Detection Simulator
**Context:** 1M1B Quantum Computing Virtual Internship — Handbook Project 8 (Beginner)

---

## 1. Summary

An AI coding assistant (an LLM-based development agent) was used during this
project as a **productivity and drafting aid**, in the same way a student might
use documentation, tutorials, or an IDE autocompleter. It was **not** used to
fabricate experimental results, and every numeric value reported in the notebook,
report, slides and dashboard was produced by **actually executing the code in
this repository**.

## 2. How AI assistance was used

| Area | How AI helped | How it was verified |
|------|---------------|---------------------|
| Physics & design | Explaining the BB84 protocol, basis sifting and the ~25 % QBER signature of an intercept-and-resend attack. | The behaviour was reproduced by running Qiskit simulations and is asserted in `tests/test_protocol.py`. |
| Code scaffolding | Drafting module structure (`alice.py`, `bob.py`, `eve.py`, `quantum_circuits.py`, …). | Code was executed; 56 automated tests pass. |
| Circuit construction | Composing the Qiskit circuits (encoding, mid-circuit measurement, `reset`, classical `if_test` for Eve). | Statevector checks in `tests/test_circuits.py`; visual inspection of the drawn circuits in `assets/`. |
| Documentation | Drafting the wording of the report, slides and README. | Content cross-checked against the actual output files in `results/`. |
| Debugging | Resolving missing dependencies (e.g. `pylatexenc`) and code errors. | Re-ran the code and the test suite. |

## 3. What was NOT done by AI

* No experimental number was invented. Tables in the report/notebook/slides are
  copied from CSV/JSON files written by `main.py` and the notebook.
* No quantum result was simulated "by hand"; the Qiskit Aer backend produced all
  measurement outcomes.

## 4. Student responsibilities

* Review and understand all code and written content before submission.
* Fill in the personal placeholders (`[STUDENT NAME]`, `[INTERNSHIP EMAIL]`,
  `[COLLEGE NAME]`) in the report, notebook and submission materials.
* Re-run `python main.py` and `python -m pytest tests -v` to confirm results on
  your own machine.
