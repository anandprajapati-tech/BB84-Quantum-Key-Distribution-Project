# BB84 Quantum Key Distribution and Eavesdropper Detection Simulator

An end-to-end, educational quantum-computing project that simulates the **BB84
quantum key distribution (QKD) protocol** with a real Qiskit quantum circuit
backend, models an **intercept-and-resend eavesdropper (Eve)**, quantifies the
resulting **Quantum Bit Error Rate (QBER)**, and demonstrates secure
**one-time-pad** encryption of a message using the sifted key.

This project was built for the **1M1B Quantum Computing Virtual Internship
(Project 8 – BB84 QKD)**.

---

## 1. Highlights

* **Real quantum simulation** – every qubit is prepared, (optionally) intercepted
  and measured on genuine Qiskit circuits executed with the Qiskit Aer
  simulator. Circuits use mid-circuit measurement, `reset`, and classical
  `if_test` conditioning to model Eve's intercept-and-resend attack.
* **12-page interactive Streamlit dashboard** that drives the same modules as the
  command-line suite and the notebook.
* **No fabricated numbers** – every figure, table and metric in the report,
  notebook and slides comes from executing the code in this repository.
* **Physics validated by 56 automated tests** (`pytest`), including the
  theoretical result that a full intercept-and-resend attack drives the QBER
  toward **25 %**.

---

## 2. The problem in one paragraph

Two parties, **Alice** and **Bob**, want to agree on a secret key over a
public channel where an adversary **Eve** may eavesdrop. Classically this is
possible only under computational assumptions. BB84 uses the no-cloning theorem
and the disturbance caused by measurement: Alice encodes each bit in a randomly
chosen basis (Z or X); Bob measures in a randomly chosen basis; they publicly
compare bases, keep only the matching bits (≈ 50 %), and then sacrifice a public
sample to estimate the error rate. A clean channel gives ≈ 0 % QBER; a fully
intercepting eavesdropper forces the QBER toward **25 %**, which is far above the
**11 %** security threshold — so the key is rejected.

---

## 3. Repository layout

```
BB84_Quantum_Key_Distribution_Project/
├── config.py                 # central configuration (parameters, paths, threshold)
├── utils.py                  # seeded RNG helpers, bit<->string, JSON I/O
├── quantum_circuits.py       # Qiskit circuit builders (encoding, measurement, Eve)
├── alice.py                  # Alice: random bits, random bases, state preparation
├── bob.py                    # Bob: random bases, measurement, bit extraction
├── eve.py                    # Eve: interception planning & basis choice
├── basis_sifting.py          # classical basis comparison / sifting
├── qber_analysis.py          # public-sample verification & QBER computation
├── quantum_simulation.py     # Aer execution, noise models, Monte-Carlo
├── bb84_protocol.py          # high-level BB84Protocol orchestration
├── otp_encryption.py         # one-time-pad encrypt / decrypt demo
├── data_analysis.py          # pandas DataFrame builders & CSV/JSON export
├── visualization.py          # Matplotlib + Plotly figures
├── main.py                   # CLI experiment-suite runner
├── app.py                    # Streamlit dashboard (12 pages)
├── visualisation / assets    # generated circuit diagrams (assets/)
├── results/                  # generated CSVs, JSON, figures/
├── screenshots/              # dashboard screenshots (12 pages)
├── tests/                    # 56 pytest tests
├── Quantum_BB84_Project.ipynb  # executed notebook with genuine outputs
├── Project_Report.docx / .pdf  # full project report
├── Project_Presentation.pptx   # 17-slide presentation
├── TESTING_REPORT.md         # testing & validation report
├── Submission_Materials/     # Google-Form submission text files
├── requirements.txt
├── AI_USAGE_DISCLOSURE.md
└── README.md
```

---

## 4. Requirements

* **Python 3.11** (tested with 3.11.9)
* The packages pinned in [`requirements.txt`](requirements.txt):

| Package | Version |
|---------|---------|
| qiskit | 2.6.3 |
| qiskit-aer | 0.18.4 |
| pylatexenc | 2.11 |
| numpy | 2.4.6 |
| pandas | 2.3.3 |
| matplotlib | 3.11.2 |
| plotly | 7.1.0 |
| streamlit | 1.67.0 |
| pytest | 9.2.0 |
| python-pptx | 1.0.2 |
| python-docx | 1.2.0 |
| jupyter / nbformat / nbconvert / ipykernel | latest |

---

## 5. Installation

```powershell
# 1. create and activate a virtual environment (recommended)
python -m venv .venv
.\.venv\Scripts\Activate.ps1        # Windows PowerShell
# source .venv/bin/activate         # macOS / Linux

# 2. install dependencies
python -m pip install --upgrade pip
pip install -r requirements.txt
```

> `pylatexenc` is required by the Qiskit Matplotlib circuit drawer; it is already
> included in `requirements.txt`.

---

## 6. Running the project

### 6.1 Command-line experiment suite (generates data + figures)

```powershell
python main.py                # full run (2000 qubits, 20 Monte-Carlo trials)
python main.py --quick        # fast sanity run
python main.py --qubits 600 --seed 7
```

This writes CSV/JSON datasets into `results/`, PNG figures into
`results/figures/`, and circuit diagrams into `assets/`.

### 6.2 Interactive Streamlit dashboard

```powershell
python -m streamlit run app.py
```

Then open the printed URL (default <http://localhost:8501>). The dashboard has 12
pages: Home, Quantum Fundamentals, BB84 Protocol, Quantum Circuits, Simulation
Control, Alice & Bob Results, Eavesdropping Detection, Noise Analysis,
Monte-Carlo Analysis, Encryption Demo, Results & Downloads, and Conclusion.

### 6.3 Jupyter notebook

```powershell
python -m jupyter notebook Quantum_BB84_Project.ipynb
```

The notebook is already executed and stored with its genuine outputs, so it can
be read directly on GitHub.

### 6.4 Tests

```powershell
python -m pytest tests -v
```

Expected result: **56 passed**. See [`TESTING_REPORT.md`](TESTING_REPORT.md).

---

## 7. Key results (from an executed run)

| Scenario | Sifted key | QBER (public sample) | Secure (< 11 %)? |
|----------|-----------:|---------------------:|:----------------:|
| No Eve, ideal channel | 996 | 0.00 % | ✅ |
| Eve 50 % intercept, ideal | 996 | 13.66 % | ❌ |
| Eve 100 % intercept, ideal | 996 | 28.11 % | ❌ |
| No Eve, noisy channel | 996 | 4.82 % | ✅ |
| Eve 100 %, noisy channel | 996 | 27.31 % | ❌ |

Interception sweep (2000 qubits per point, full-key QBER): the QBER rises
monotonically from **0 %** (no Eve) through **4.6 %** (25 %), **14.6 %** (50 %),
**19.7 %** (75 %) to **28.7 %** (100 %) — matching the ~25 % theoretical
prediction for a complete intercept-and-resend attack.

All runs are bit-for-bit reproducible: every source of randomness (Alice's bits
and bases, Bob's bases, Eve's choices and the Aer measurement seed) is derived
from the experiment seed.

---

## 8. Methodology (short)

1. **Prepare** – Alice picks a random bit and basis for each qubit and applies
   `X` (bit 1, Z basis) or `X`+`H` (bit 1, X basis); `H` alone for bit 0 in the X
   basis.
2. **Transmit** – Eve, with probability `p`, measures the qubit (mid-circuit
   measurement) and re-prepares a fresh qubit in the basis she used, then sends
   it on.
3. **Measure** – Bob measures in his randomly chosen basis.
4. **Sift** – Alice and Bob publicly compare bases; mismatches are discarded
   (≈ 50 % kept).
5. **Verify** – a public random sample of the sifted key is compared and the
   **QBER** is computed; if QBER exceeds the threshold, the key is discarded.
6. **Encrypt** – the remaining key bits drive a one-time-pad encryption demo.

---

## 9. Docker (optional)

No Dockerfile is required for the internship submission; the project runs with a
plain Python 3.11 environment as described above.

---

## 10. Author / acknowledgement

Built as part of the **1M1B Quantum Computing Virtual Internship**. See
[`AI_USAGE_DISCLOSURE.md`](AI_USAGE_DISCLOSURE.md) for a full disclosure of how
AI assistance was used and [`TESTING_REPORT.md`](TESTING_REPORT.md) for the
validation evidence.
