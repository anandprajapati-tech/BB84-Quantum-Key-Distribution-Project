"""
app.py
======
BB84 Quantum Key Distribution Simulator
Interactive Quantum Secure Communication and Eavesdropping Detection Platform

A Streamlit dashboard that drives the real Qiskit/Aer BB84 modules in this
project.  Run it with:

    streamlit run app.py
"""

from __future__ import annotations

import io
import json
import os
from datetime import datetime

import numpy as np
import pandas as pd
import plotly.graph_objects as go
import streamlit as st

from config import (
    ExperimentConfig,
    EVE_PROBABILITY_LEVELS,
    DEFAULT_NUM_QUBITS,
    DEFAULT_SEED,
    QBER_THRESHOLD,
    RESULTS_DIR,
    FIGURES_DIR,
    DEFAULT_OTP_MESSAGE,
)
from quantum_simulation import (
    run_bb84_experiment,
    run_monte_carlo,
    run_measurement_histogram,
    statevector_of,
)
from bb84_protocol import BB84Protocol
import data_analysis as da
import visualization as viz
from quantum_circuits import draw_circuit
from otp_encryption import onetime_pad_demo
from utils import bits_to_string

# ---------------------------------------------------------------------------
# Page configuration & styling
# ---------------------------------------------------------------------------
st.set_page_config(
    page_title="BB84 Quantum Key Distribution Simulator",
    page_icon="⚛️",
    layout="wide",
    initial_sidebar_state="expanded",
)

CUSTOM_CSS = """
<style>
    .main { background-color: #0e1117; }
    .metric-card {
        background: linear-gradient(135deg, #1b2735 0%, #243b55 100%);
        border: 1px solid #2e4a6b; border-radius: 12px; padding: 16px 18px;
        margin-bottom: 10px;
    }
    .metric-card h4 { margin: 0; color: #8fb8de; font-size: 0.85rem; font-weight: 500; }
    .metric-card h2 { margin: 4px 0 0 0; color: #ffffff; font-size: 1.7rem; }
    .metric-card p { margin: 2px 0 0 0; color: #9fb3c8; font-size: 0.78rem; }
    .hero {
        background: linear-gradient(135deg, #0f2027 0%, #203a43 50%, #2c5364 100%);
        border-radius: 16px; padding: 28px 32px; margin-bottom: 18px;
        border: 1px solid #2e4a6b;
    }
    .hero h1 { color: #ffffff; margin: 0; font-size: 2.0rem; }
    .hero h3 { color: #9ecbff; margin: 6px 0 0 0; font-weight: 400; font-size: 1.05rem; }
    .concept-box {
        background: #16202c; border-left: 4px solid #4f9cf9; border-radius: 8px;
        padding: 12px 16px; margin: 8px 0;
    }
    .verdict-ok { background:#0f3d2e; border-left:4px solid #2ca02c; padding:12px 16px; border-radius:8px;}
    .verdict-bad { background:#3d0f14; border-left:4px solid #d62728; padding:12px 16px; border-radius:8px;}
    code { color: #7ee787; }
</style>
"""
st.markdown(CUSTOM_CSS, unsafe_allow_html=True)


# ---------------------------------------------------------------------------
# Cached heavy computations
# ---------------------------------------------------------------------------
@st.cache_data(show_spinner=False)
def run_monte_carlo_cached(probabilities, trials, num_qubits, seed, noise_on):
    records = run_monte_carlo(list(probabilities), trials, num_qubits, base_seed=seed, noise_on=noise_on)
    df = da.monte_carlo_dataframe(records)
    return df, da.monte_carlo_summary(df)


@st.cache_data(show_spinner=False)
def histogram_cached(bit, prep, meas, shots):
    return run_measurement_histogram(bit, prep, meas, shots=shots)


# ---------------------------------------------------------------------------
# Session state helpers
# ---------------------------------------------------------------------------
def get_result():
    return st.session_state.get("result")


def store_result(result):
    st.session_state["result"] = result


def metric_card(title: str, value: str, subtitle: str = ""):
    st.markdown(
        f"<div class='metric-card'><h4>{title}</h4><h2>{value}</h2><p>{subtitle}</p></div>",
        unsafe_allow_html=True,
    )


def hex_key(key_bits, max_bits=64) -> str:
    """Render part of a bit key as readable hex for display."""
    bits = [int(b) for b in key_bits[:max_bits]]
    if not bits:
        return "(empty)"
    # pad to a multiple of 4
    while len(bits) % 4:
        bits.append(0)
    hexstr = "".join(format(int("".join(map(str, bits[i:i+4])), 2), "x") for i in range(0, len(bits), 4))
    return hexstr.upper()


# ---------------------------------------------------------------------------
# Pages
# ---------------------------------------------------------------------------
def page_home():
    st.markdown(
        """
        <div class="hero">
            <h1>⚛️ BB84 Quantum Key Distribution Simulator</h1>
            <h3>Interactive Quantum Secure Communication and Eavesdropping Detection Platform</h3>
            <p style="color:#c7d6e5;margin-top:10px;">
            A practical quantum computing approach to secure communication, built with
            Python, Qiskit and Qiskit Aer.
            </p>
        </div>
        """,
        unsafe_allow_html=True,
    )

    c1, c2, c3, c4 = st.columns(4)
    with c1:
        metric_card("Protocol", "BB84", "Bennett & Brassard, 1984")
    with c2:
        metric_card("Security basis", "No-Cloning", "Measurement disturbance")
    with c3:
        metric_card("Detection metric", "QBER", f"Threshold {QBER_THRESHOLD*100:.0f}%")
    with c4:
        metric_card("Simulator", "Qiskit Aer", "Ideal + noisy channels")

    st.subheader("Problem Statement")
    st.write(
        "Modern digital communication relies on securely establishing a shared secret key. "
        "Traditional key-exchange methods rest on mathematical assumptions that may be broken by "
        "future large-scale quantum computers. A second, equally important concern is the "
        "unauthorised interception of communication. BB84 Quantum Key Distribution uses the "
        "principles of quantum measurement and incompatible measurement bases to establish a "
        "shared key between two parties and to *detect* any disturbance caused by an eavesdropper."
    )

    st.subheader("Project Objectives")
    col1, col2 = st.columns(2)
    with col1:
        st.markdown(
            """
            - Demonstrate the four BB84 quantum states (Z and X bases)
            - Generate random bits and random bases for Alice and Bob
            - Build and execute **real Qiskit circuits** on Qiskit Aer
            - Perform basis sifting to obtain the shared sifted key
            - Estimate the Quantum Bit Error Rate (QBER)
            - Detect an intercept-and-resend eavesdropper (Eve)
            """
        )
    with col2:
        st.markdown(
            """
            - Support configurable interception rates (0–100 %)
            - Model an optional noisy quantum channel
            - Run Monte-Carlo experiments (mean QBER, std, detection rate)
            - Optional One-Time-Pad encryption demonstration
            - Export raw measurement data (CSV / JSON)
            - Provide professional, interactive visualisations
            """
        )

    st.subheader("Key Features")
    f1, f2, f3 = st.columns(3)
    with f1:
        st.info("**Quantum core**\n\nReal Qiskit circuits, Hadamard & Pauli-X gates, single-shot measurement per qubit.")
    with f2:
        st.success("**Eavesdropper detection**\n\nEve performs a genuine intercept-and-resend attack inside the circuit.")
    with f3:
        st.warning("**Analysis**\n\nQBER analysis, noise extension, Monte-Carlo statistics and OTP demo.")

    st.subheader("Technology Stack")
    st.markdown(
        "`Python 3.11` · `Qiskit 2.x` · `Qiskit Aer` · `NumPy` · `Pandas` · "
        "`Matplotlib` · `Plotly` · `Streamlit` · `pytest`"
    )

    st.info(
        "**Note on scope** – This is an educational simulator. It faithfully demonstrates the BB84 "
        "protocol and eavesdropper detection on a quantum simulator but does not provide real-world "
        "quantum network security."
    )


def page_fundamentals():
    st.header("Quantum Computing Fundamentals")
    st.write("A beginner-friendly tour of the ideas behind BB84.")

    concepts = [
        ("Classical bit", "A classical bit is either 0 or 1 — a definite, readable value."),
        ("Qubit", "A qubit is a two-level quantum system that can be in a superposition "
                  "α|0⟩ + β|1⟩ with |α|² + |β|² = 1."),
        ("Superposition", "Unlike a classical bit, a qubit can exist in a combination of "
                          "|0⟩ and |1⟩ until it is measured."),
        ("Measurement", "Measuring a qubit in the computational basis yields 0 with "
                        "probability |α|² and 1 with probability |β|², collapsing the state."),
        ("Z-basis", "The computational basis {|0⟩, |1⟩}. A measurement here returns the "
                    "value Alice encoded if she also used Z."),
        ("X-basis", "The Hadamard basis {|+⟩, |−⟩}. Measuring a Z-state in the X-basis gives a "
                    "random result — this is the source of eavesdropper detection."),
        ("Hadamard gate (H)", "Creates superposition: H|0⟩ = |+⟩, H|1⟩ = |−⟩. It also maps "
                              "between the Z and X bases."),
        ("Pauli-X gate (X)", "The quantum NOT gate: X|0⟩ = |1⟩ and X|1⟩ = |0⟩."),
        ("No-cloning theorem", "An unknown quantum state cannot be copied perfectly, so an "
                               "eavesdropper must measure — and thereby disturb — the qubit."),
        ("QBER", "The Quantum Bit Error Rate is the fraction of mismatching bits after sifting; "
                 "a non-zero value reveals eavesdropping or noise."),
    ]
    for name, desc in concepts:
        st.markdown(f"<div class='concept-box'><b>{name}</b><br>{desc}</div>", unsafe_allow_html=True)

    st.subheader("The four BB84 states")
    cols = st.columns(4)
    state_info = [("Z", 0, "|0⟩"), ("Z", 1, "|1⟩"), ("X", 0, "|+⟩"), ("X", 1, "|−⟩")]
    for col, (basis, bit, label) in zip(cols, state_info):
        with col:
            sv = statevector_of(bit, basis)
            st.markdown(f"**{basis}{bit} = {label}**")
            st.code(
                f"a0 = {sv[0].real:+.3f}{sv[0].imag:+.3f}i\n"
                f"a1 = {sv[1].real:+.3f}{sv[1].imag:+.3f}i",
                language="text",
            )

    st.subheader("Measurement disturbance demonstration")
    cc1, cc2 = st.columns(2)
    with cc1:
        st.markdown("Prepare **|1⟩** (Z basis), measure in the **Z** basis → always 1.")
        counts = histogram_cached(1, "Z", "Z", 1000)
        st.plotly_chart(viz.plotly_histogram(counts, "Z-encoded |1⟩ measured in Z basis"),
                        use_container_width=True)
    with cc2:
        st.markdown("Prepare **|1⟩** (Z basis), measure in the **X** basis → ~50 / 50.")
        counts2 = histogram_cached(1, "Z", "X", 1000)
        st.plotly_chart(viz.plotly_histogram(counts2, "Z-encoded |1⟩ measured in X basis"),
                        use_container_width=True)

    st.success(
        "Measuring in the wrong basis randomises the result. Eve cannot learn the bit *and* stay "
        "undetected — this is the heart of BB84."
    )


def page_protocol():
    st.header("The BB84 Protocol")
    st.write(
        "BB84 (Bennett & Brassard, 1984) lets Alice and Bob agree on a secret key while detecting "
        "an eavesdropper. The steps are shown below."
    )
    steps = [
        ("1. Preparation", "Alice generates a random bit and a random basis (Z or X) for every qubit "
                           "and encodes the qubit accordingly."),
        ("2. Transmission", "The qubits travel through the quantum channel. Eve may intercept and "
                            "resend some of them."),
        ("3. Measurement", "Bob independently chooses a random basis for each qubit and measures it."),
        ("4. Sifting", "Alice and Bob publicly compare bases and keep only the positions where the "
                       "bases matched (~50%)."),
        ("5. Estimation", "They compare a random sample of the sifted key to estimate the QBER."),
        ("6. Decision", "If QBER ≤ threshold the key is kept; otherwise the protocol is aborted."),
    ]
    for title, desc in steps:
        st.markdown(f"**{title}** — {desc}")

    st.markdown("---")
    a, b, c = st.columns(3)
    with a:
        st.markdown("### 👩 Alice\nGenerates bits & bases.\n\nEncodes qubits with **X / H** gates.")
    with b:
        st.markdown("### 🌐 Quantum channel\nQubits travel to Bob.\n\nOptional **Eve** attack + noise.")
    with c:
        st.markdown("### 👨 Bob\nChooses random bases.\n\nMeasures and records outcomes.")

    if st.button("🕵️ Show Eve's attack detail"):
        st.warning(
            "**Intercept-and-resend:** Eve measures each intercepted qubit in a random basis and "
            "sends a fresh qubit matching her result. When her basis differs from Alice's, she "
            "introduces an error 50% of the time — producing an overall QBER of 25% for a full attack."
        )

    st.code(
        "QBER_expected(full attack) = 1/2 (wrong base prob) x 1/2 (wrong value prob) = 25%",
        language="text",
    )


def page_circuits():
    st.header("Quantum Circuits")
    st.write("These are **real Qiskit circuits** built by `quantum_circuits.py`.")

    proto = BB84Protocol(ExperimentConfig(num_qubits=8, seed=1, eve_on=True, eve_probability=1.0))
    examples = proto.example_circuits()

    tab1, tab2, tab3 = st.tabs(["Transmission (no Eve)", "Transmission (with Eve)", "Circuit images"])
    with tab1:
        st.markdown("**Alice Z1 → Bob Z** (bit = 1 encoded in Z, measured in Z)")
        st.code(examples["alice_z1"].draw(output="text", fold=120), language="text")
        st.markdown("**Alice X1 → Bob X** (bit = 1 encoded in X)")
        st.code(examples["alice_x1"].draw(output="text", fold=120), language="text")
    with tab2:
        st.markdown("**Eve intercept-and-resend** (mid-circuit measurement + conditional re-preparation)")
        st.code(examples["eve_attack"].draw(output="text", fold=120), language="text")
        st.caption("Eve measures in the X basis (her H + measure), resets the qubit and re-prepares "
                   "the state conditioned on her classical outcome before Bob measures.")
    with tab3:
        img = os.path.join(os.path.dirname(os.path.abspath(__file__)), "assets")
        for fname in sorted(os.listdir(img)):
            if fname.endswith(".png"):
                st.image(os.path.join(img, fname), caption=fname, use_container_width=True)


def page_simulation_control():
    st.header("Simulation Control")
    st.write("Configure the BB84 experiment and run it on Qiskit Aer.")

    with st.form("sim_form"):
        c1, c2, c3 = st.columns(3)
        with c1:
            num_qubits = st.slider("Number of qubits", 20, 2000, DEFAULT_NUM_QUBITS, step=20)
            seed = st.number_input("Random seed", value=DEFAULT_SEED, step=1)
        with c2:
            eve_on = st.checkbox("Eve ON (intercept-and-resend)", value=True)
            eve_probability = st.slider("Interception probability", 0.0, 1.0, 0.5, step=0.05)
        with c3:
            noise_on = st.checkbox("Noise ON (depolarizing + readout)", value=False)
            sample_fraction = st.slider("Sample fraction for QBER", 0.05, 0.9, 0.25, step=0.05)

        d1, d2, d3 = st.columns(3)
        with d1:
            depolarizing_p = st.slider("Depolarizing probability", 0.0, 0.2, 0.02, step=0.01)
        with d2:
            readout_error_p = st.slider("Readout error probability", 0.0, 0.2, 0.02, step=0.01)
        with d3:
            mc_trials = st.slider("Monte-Carlo trials", 5, 50, 20, step=5)

        submitted = st.form_submit_button("🚀 START SIMULATION", use_container_width=True)

    b1, b2, b3 = st.columns(3)
    with b1:
        reset = st.button("🔄 RESET", use_container_width=True)
    with b2:
        run_mc = st.button("📊 RUN MONTE-CARLO", use_container_width=True)
    with b3:
        export = st.button("⬇️ EXPORT RESULTS", use_container_width=True)

    if reset:
        for k in ("result", "mc_df", "mc_summary"):
            st.session_state.pop(k, None)
        st.success("Session reset.")

    if submitted or run_mc:
        cfg = ExperimentConfig(
            num_qubits=int(num_qubits), seed=int(seed), eve_on=eve_on,
            eve_probability=eve_probability, noise_on=noise_on,
            depolarizing_p=depolarizing_p, readout_error_p=readout_error_p,
            sample_fraction=sample_fraction,
        )
        with st.spinner("Running BB84 on Qiskit Aer ..."):
            store_result(run_bb84_experiment(cfg))
        with st.spinner("Running Monte-Carlo experiments ..."):
            df, summary = run_monte_carlo_cached(
                tuple(EVE_PROBABILITY_LEVELS), int(mc_trials), int(min(num_qubits, 400)),
                int(seed), bool(noise_on))
            st.session_state["mc_df"] = df
            st.session_state["mc_summary"] = summary
        st.success("Simulation complete. Explore the results pages.")

    res = get_result()
    if res is None:
        st.info("No results yet. Press **START SIMULATION** to run the protocol.")
    else:
        g1, g2, g3, g4 = st.columns(4)
        with g1:
            metric_card("Sifted key length", f"{res['sifted_length']}", f"of {res['config']['num_qubits']} qubits")
        with g2:
            metric_card("QBER", f"{res['qber_percent']:.2f}%", f"threshold {res['threshold_percent']:.0f}%")
        with g3:
            metric_card("Eve intercept rate", f"{res['eve_actual_rate']*100:.0f}%", "empirical")
        with g4:
            metric_card("Key accepted", "YES" if res["secure"] else "NO", res["verdict"][:40])

    if export:
        payload = json.dumps(
            {k: v for k, v in (get_result() or {}).items()},
            indent=2, default=str,
        )
        st.download_button("Download simulation_results.json", payload,
                           file_name="simulation_results.json", mime="application/json")


def page_alice_bob():
    st.header("Alice & Bob Results")
    res = get_result()
    if res is None:
        st.info("Run the simulation first (Simulation Control page).")
        return

    st.subheader("Transmitted qubits")
    n = res["config"]["num_qubits"]
    df = pd.DataFrame({
        "Position": range(n),
        "Alice bit": res["alice_bits"],
        "Alice basis": res["alice_bases"],
        "Bob basis": res["bob_bases"],
        "Bob measured bit": res["bob_results"],
        "Basis match": ["✅" if a == b else "❌" for a, b in zip(res["alice_bases"], res["bob_bases"])],
    })
    st.dataframe(df.head(50), use_container_width=True)
    st.caption(f"Showing the first 50 of {n} qubits.")

    k1, k2, k3 = st.columns(3)
    with k1:
        metric_card("Matching positions", str(len(res["matching_indices"])), "retained after sifting")
    with k2:
        metric_card("Discarded positions", str(len(res["discarded_indices"])), "basis mismatch")
    with k3:
        metric_card("Sifting ratio", f"{res['sifting_ratio']*100:.1f}%", "expect ≈ 50%")

    st.subheader("Sifted keys")
    c1, c2 = st.columns(2)
    with c1:
        st.markdown("**Alice's sifted key (first 64 bits)**")
        st.code(bits_to_string(res["alice_sifted_key"][:64]) or "(empty)", language="text")
        st.caption(f"Hex (first 64 bits): {hex_key(res['alice_sifted_key'])}")
    with c2:
        st.markdown("**Bob's sifted key (first 64 bits)**")
        st.code(bits_to_string(res["bob_sifted_key"][:64]) or "(empty)", language="text")
        st.caption(f"Hex (first 64 bits): {hex_key(res['bob_sifted_key'])}")

    comp = da.alice_bob_comparison_dataframe(res, limit=200)
    st.plotly_chart(viz.plotly_key_comparison(comp), use_container_width=True)

    st.subheader("Basis distribution")
    bc1, bc2 = st.columns(2)
    basis_df = da.basis_dataframe(res)
    with bc1:
        st.plotly_chart(viz.plotly_basis_donut(basis_df), use_container_width=True)
    with bc2:
        if res.get("eve_bases") is not None:
            eve_series = basis_df["eve_basis"].value_counts().to_dict()
            fig = go.Figure(go.Pie(labels=list(eve_series.keys()), values=list(eve_series.values()), hole=0.5))
            fig.update_layout(title="Eve basis distribution (incl. '-' = skipped)", height=380)
            st.plotly_chart(fig, use_container_width=True)
        else:
            st.info("Eve is disabled in this run.")


def page_eavesdropping():
    st.header("Eavesdropping Detection")
    res = get_result()
    if res is None:
        st.info("Run the simulation first (Simulation Control page).")
        return

    c1, c2, c3, c4 = st.columns(4)
    with c1:
        metric_card("Interception rate", f"{res['eve_actual_rate']*100:.1f}%", "empirical")
    with c2:
        metric_card("Checked bits", str(res["checked_bits"]), "public sample")
    with c3:
        metric_card("Mismatching bits", str(res["mismatching_bits"]), "errors found")
    with c4:
        metric_card("QBER", f"{res['qber_percent']:.2f}%", f"threshold {res['threshold_percent']:.0f}%")

    if res["secure"]:
        st.markdown(f"<div class='verdict-ok'><b>✅ {res['verdict']}</b></div>", unsafe_allow_html=True)
    else:
        st.markdown(f"<div class='verdict-bad'><b>🚨 {res['verdict']}</b></div>", unsafe_allow_html=True)

    st.subheader("Sample verification detail")
    v1, v2 = st.columns([2, 1])
    with v1:
        fig = go.Figure(go.Pie(
            labels=["Matching", "Mismatching"],
            values=[res["matching_bits"], res["mismatching_bits"]],
            hole=0.55,
            marker=dict(colors=["#2ca02c", "#d62728"]),
        ))
        fig.update_layout(title="Public sample comparison", height=380)
        st.plotly_chart(fig, use_container_width=True)
    with v2:
        st.markdown("**Interpretation**")
        st.markdown(
            f"- Expected QBER without Eve: **≈ 0 %**\n"
            f"- Expected QBER with full interception: **≈ 25 %**\n"
            f"- Observed full-key QBER: **{res['full_key_qber']*100:.2f} %**\n"
            f"- Full-key errors: **{res['full_key_errors']}**"
        )
        st.caption("The public sample estimate has statistical uncertainty; small samples vary a lot.")

    st.subheader("Full sifted-key error rate")
    err_df = pd.DataFrame({
        "Metric": ["Sifted length", "Errors in sifted key", "Error rate (full key)", "Sample QBER"],
        "Value": [res["sifted_length"], res["errors_in_sifted"],
                  f"{res['full_key_qber']*100:.2f} %", f"{res['qber_percent']:.2f} %"],
    })
    st.dataframe(err_df, use_container_width=True, hide_index=True)


def page_noise():
    st.header("Noise Analysis")
    st.write("Compares the ideal channel with a noisy channel (depolarizing noise + readout error).")
    res = get_result()
    if res is None:
        st.info("Run the simulation first (Simulation Control page).")
        return

    st.subheader("Run the ideal vs noisy comparison")
    n = st.slider("Qubits for the comparison", 100, 1000, 300, step=50, key="noise_qubits")
    if st.button("▶️ RUN IDEAL vs NOISY", use_container_width=True):
        ideal = run_bb84_experiment(ExperimentConfig(num_qubits=n, seed=7,
                                                     eve_on=False, noise_on=False))
        noisy = run_bb84_experiment(ExperimentConfig(num_qubits=n, seed=7, eve_on=False, noise_on=True))
        st.session_state["noise_compare"] = (ideal, noisy)

    pair = st.session_state.get("noise_compare")
    if pair:
        ideal, noisy = pair
        df = pd.DataFrame({
            "Channel": ["Ideal", "Noisy"],
            "QBER (%)": [round(ideal["qber_percent"], 3), round(noisy["qber_percent"], 3)],
            "Errors": [ideal["errors_in_sifted"], noisy["errors_in_sifted"]],
            "Sifted length": [ideal["sifted_length"], noisy["sifted_length"]],
        })
        st.dataframe(df, use_container_width=True, hide_index=True)
        fig = go.Figure(go.Bar(x=df["Channel"], y=df["QBER (%)"], text=df["QBER (%)"], textposition="outside",
                               marker_color=["#2ca02c", "#ff7f0e"]))
        fig.add_hline(y=QBER_THRESHOLD * 100, line_dash="dash", line_color="grey",
                      annotation_text=f"Threshold {QBER_THRESHOLD*100:.0f}%")
        fig.update_layout(title="Ideal vs Noisy channel QBER", yaxis_title="QBER (%)", height=420)
        st.plotly_chart(fig, use_container_width=True)
    else:
        st.info("Press the button to run the comparison.")


def page_monte_carlo():
    st.header("Monte-Carlo Analysis")
    st.write("Repeats the protocol many times per interception level to study statistical behaviour.")
    mc_df = st.session_state.get("mc_df")
    mc_summary = st.session_state.get("mc_summary")
    if mc_df is None:
        st.info("Press **RUN MONTE-CARLO** on the Simulation Control page (or START SIMULATION).")
        return

    st.dataframe(mc_summary, use_container_width=True, hide_index=True)
    st.plotly_chart(viz.plotly_eve_vs_qber(mc_summary), use_container_width=True)

    fig = go.Figure()
    for p in sorted(mc_df["eve_probability"].unique()):
        sub = mc_df[mc_df["eve_probability"] == p]
        fig.add_trace(go.Box(y=sub["qber_percent"], name=f"{int(p*100)}%", boxmean=True))
    fig.add_hline(y=QBER_THRESHOLD * 100, line_dash="dash", line_color="grey")
    fig.update_layout(title="QBER distribution per interception level", yaxis_title="QBER (%)", height=440)
    st.plotly_chart(fig, use_container_width=True)

    st.subheader("Detection frequency")
    det = go.Figure(go.Bar(x=[f"{int(p*100)}%" for p in mc_summary["eve_probability"]],
                           y=mc_summary["detection_frequency"],
                           marker_color="#4f9cf9"))
    det.update_layout(yaxis_title="Fraction of runs detected", xaxis_title="Interception probability", height=380)
    st.plotly_chart(det, use_container_width=True)


def page_encryption():
    st.header("Encryption Demo (One-Time Pad)")
    st.write("Use the sifted key from the last run as a one-time pad to encrypt a short message.")
    res = get_result()
    if res is None:
        st.info("Run the simulation first (Simulation Control page).")
        return

    message = st.text_input("Message to encrypt", value=DEFAULT_OTP_MESSAGE)
    key_bits = res.get("final_alice_key", [])
    needed = len(message) * 8
    st.caption(f"Key bits available: {len(key_bits)} · bits needed for this message: {needed} "
               f"(publicly disclosed sample bits are excluded)")

    if st.button("🔐 ENCRYPT & DECRYPT", use_container_width=True):
        try:
            demo = onetime_pad_demo(message, key_bits)
            st.success("Encryption and decryption completed.")
            a, b, c = st.columns(3)
            with a:
                st.markdown("**Original**")
                st.code(f"{demo['message']}\n{demo['message_binary']}", language="text")
            with b:
                st.markdown("**Cipher (XOR with OTP)**")
                st.code(demo["cipher_binary"], language="text")
            with c:
                st.markdown("**Decrypted**")
                st.code(f"{demo['decrypted']}\n{'✅ match' if demo['success'] else '❌ mismatch'}", language="text")
            st.markdown("**Key used (one-time, never reused)**")
            st.code(bits_to_string(demo["used_key"][:128]), language="text")
        except ValueError as exc:
            st.error(f"⚠️ {exc}")

    st.warning("Educational demonstration only — not a production cryptographic system. "
               "Never reuse a one-time-pad key.")


def page_downloads():
    st.header("Results & Downloads")
    st.write("Download the real simulation data and figures.")

    cols = st.columns(3)
    csv_files = [f for f in os.listdir(RESULTS_DIR) if f.endswith(".csv")]
    json_files = [f for f in os.listdir(RESULTS_DIR) if f.endswith(".json")]
    for i, fname in enumerate(csv_files):
        path = os.path.join(RESULTS_DIR, fname)
        with cols[i % 3]:
            with open(path, "rb") as fh:
                st.download_button(f"⬇️ {fname}", fh.read(), file_name=fname, mime="text/csv",
                                   use_container_width=True, key=f"dl_csv_{fname}")
    for j, fname in enumerate(json_files):
        path = os.path.join(RESULTS_DIR, fname)
        with cols[j % 3]:
            with open(path, "rb") as fh:
                st.download_button(f"⬇️ {fname}", fh.read(), file_name=fname, mime="application/json",
                                   use_container_width=True, key=f"dl_json_{fname}")

    st.subheader("Current session result")
    res = get_result()
    if res is not None:
        payload = json.dumps(res, indent=2, default=str)
        st.download_button("⬇️ Download current session (JSON)", payload,
                           file_name="session_result.json", mime="application/json")

    st.subheader("Generated figures")
    fig_files = [f for f in sorted(os.listdir(FIGURES_DIR)) if f.endswith(".png")]
    if fig_files:
        for fname in fig_files:
            st.image(os.path.join(FIGURES_DIR, fname), caption=fname, use_container_width=True)
    else:
        st.info("No figures found. Run `python main.py` to generate them.")


def page_conclusion():
    st.header("Conclusion")
    st.subheader("Observations")
    st.markdown(
        """
        - **Sifting** reliably keeps ≈ 50 % of the transmitted qubits, exactly as predicted, because
          Alice and Bob pick bases independently and agree by chance half of the time.
        - **Without Eve** (ideal channel) the sifted keys agree perfectly — QBER ≈ 0 %.
        - **With a full intercept-and-resend attack** the measured QBER rises towards ≈ 25 %, which is
          far above the 11 % threshold, so the key is rejected.
        - **Partial interception** raises the QBER proportionally to the fraction of qubits Eve attacks
          (≈ 25 % × p), confirming the theoretical prediction.
        - **Noise** alone can push the QBER up modestly; excessive noise can cause a false rejection,
          illustrating the trade-off between security and channel quality.
        """
    )

    st.subheader("Learnings")
    st.markdown(
        """
        - Quantum measurement is *destructive*: you cannot read an unknown qubit without changing it.
        - The no-cloning theorem is what makes eavesdropping detectable.
        - A shared secret key can be established from a *public* discussion, as long as the quantum
          channel is monitored.
        - Statistics matter: small samples give noisy QBER estimates and unreliable verdicts.
        """
    )

    st.subheader("Limitations")
    st.markdown(
        """
        - This is a **simulator**, not a real quantum network; there is no hardware noise beyond the
          simple model implemented here.
        - The QBER sample test is a simplified eavesdropper-detection method (no full error-correction
          or privacy amplification).
        - Only the intercept-and-resend attack is modelled; more advanced attacks are out of scope.
        """
    )

    st.subheader("Future Scope")
    st.markdown(
        """
        - Add full key reconciliation (Cascade / LDPC) and privacy amplification.
        - Extend to the E91 (entanglement-based) and B92 protocols.
        - Run on real IBM Quantum hardware via Qiskit Runtime.
        - Model realistic fibre loss, dark counts and detector efficiency.
        """
    )

    st.success("BB84 demonstrates that quantum mechanics can be used not only to establish a secret "
               "key but to *prove* that no one is listening.")


# ---------------------------------------------------------------------------
# Router
# ---------------------------------------------------------------------------
PAGES = {
    "🏠 Home": page_home,
    "🧪 Quantum Fundamentals": page_fundamentals,
    "🔗 BB84 Protocol": page_protocol,
    "⚛️ Quantum Circuits": page_circuits,
    "🎛️ Simulation Control": page_simulation_control,
    "👥 Alice & Bob Results": page_alice_bob,
    "🕵️ Eavesdropping Detection": page_eavesdropping,
    "🌫️ Noise Analysis": page_noise,
    "📊 Monte-Carlo Analysis": page_monte_carlo,
    "🔐 Encryption Demo": page_encryption,
    "⬇️ Results & Downloads": page_downloads,
    "🏁 Conclusion": page_conclusion,
}


def main():
    st.sidebar.title("⚛️ BB84 QKD Simulator")
    st.sidebar.caption("Quantum secure communication & eavesdropper detection")
    choice = st.sidebar.radio("Navigate", list(PAGES.keys()), label_visibility="collapsed")
    st.sidebar.markdown("---")
    st.sidebar.markdown(
        f"**Threshold:** {QBER_THRESHOLD*100:.0f} %\n\n"
        f"**Backend:** Qiskit Aer\n\n"
        f"**Bases:** Z / X"
    )
    st.sidebar.markdown("---")
    st.sidebar.caption("Educational simulator · 1M1B Quantum Computing Internship · Project 8")
    PAGES[choice]()


if __name__ == "__main__":
    main()
