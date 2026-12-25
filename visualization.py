"""
visualization.py
================
All the charts used by the project (Matplotlib for static PNGs that go into
the report/PPT, Plotly for the interactive charts in the Streamlit app).

Every plot is generated from *real* simulation output – nothing is
fabricated.
"""

from __future__ import annotations

import os
from typing import Dict, Sequence

import matplotlib
matplotlib.use("Agg")  # headless backend – safe for scripts and servers

import matplotlib.pyplot as plt
import numpy as np
import pandas as pd
import plotly.express as px
import plotly.graph_objects as go

from config import FIGURES_DIR, QBER_THRESHOLD


# ---------------------------------------------------------------------------
# Shared styling
# ---------------------------------------------------------------------------
ACCENT = "#1f77b4"
GREEN = "#2ca02c"
RED = "#d62728"
GREY = "#7f7f7f"

plt.rcParams.update(
    {
        "figure.dpi": 120,
        "savefig.dpi": 130,
        "font.size": 10,
        "axes.grid": True,
        "grid.alpha": 0.3,
        "axes.spines.top": False,
        "axes.spines.right": False,
    }
)


def _save(fig, filename: str) -> str:
    os.makedirs(FIGURES_DIR, exist_ok=True)
    path = os.path.join(FIGURES_DIR, filename)
    fig.tight_layout()
    fig.savefig(path, bbox_inches="tight")
    plt.close(fig)
    return path


# ---------------------------------------------------------------------------
# 1. QBER comparison across scenarios
# ---------------------------------------------------------------------------
def plot_qber_comparison(df: pd.DataFrame, filename: str = "qber_comparison.png") -> str:
    fig, ax = plt.subplots(figsize=(8, 4.2))
    colors = [RED if not s else GREEN for s in df["secure"]]
    ax.bar(df["scenario"], df["qber_percent"], color=colors, edgecolor="black", linewidth=0.5)
    ax.axhline(QBER_THRESHOLD * 100, color=GREY, linestyle="--",
               label=f"Threshold ({QBER_THRESHOLD*100:.0f}%)")
    for i, v in enumerate(df["qber_percent"]):
        ax.text(i, v + 0.4, f"{v:.2f}%", ha="center", fontsize=8)
    ax.set_ylabel("QBER (%)")
    ax.set_title("Observed QBER by scenario")
    ax.legend()
    plt.setp(ax.get_xticklabels(), rotation=15, ha="right")
    return _save(fig, filename)


# ---------------------------------------------------------------------------
# 2. Eve interception probability vs QBER
# ---------------------------------------------------------------------------
def plot_eve_vs_qber(summary: pd.DataFrame, filename: str = "eve_vs_qber.png") -> str:
    fig, ax = plt.subplots(figsize=(7.5, 4.2))
    x = summary["eve_probability"] * 100
    ax.errorbar(
        x,
        summary["mean_qber_percent"],
        yerr=summary["std_qber_percent"],
        marker="o",
        capsize=4,
        color=ACCENT,
        label="Observed mean QBER",
    )
    theory = np.array(x) * 0.25
    ax.plot(x, theory, linestyle="--", color=RED, label="Theoretical 25% x p")
    ax.axhline(QBER_THRESHOLD * 100, color=GREY, linestyle=":",
               label=f"Threshold ({QBER_THRESHOLD*100:.0f}%)")
    ax.set_xlabel("Eve interception probability (%)")
    ax.set_ylabel("QBER (%)")
    ax.set_title("QBER vs Eve interception probability (Monte-Carlo)")
    ax.legend()
    return _save(fig, filename)


# ---------------------------------------------------------------------------
# 3. Measurement histogram
# ---------------------------------------------------------------------------
def plot_measurement_histogram(
    counts: Dict[str, int],
    filename: str = "measurement_histogram.png",
    title: str = "Measurement outcomes",
) -> str:
    fig, ax = plt.subplots(figsize=(4.6, 3.6))
    labels = sorted(counts.keys())
    values = [counts[k] for k in labels]
    ax.bar(labels, values, color=[ACCENT, RED][: len(labels)], edgecolor="black", linewidth=0.5)
    for i, v in enumerate(values):
        ax.text(i, v, str(v), ha="center", va="bottom", fontsize=9)
    ax.set_xlabel("Measured bit")
    ax.set_ylabel("Counts")
    ax.set_title(title)
    return _save(fig, filename)


# ---------------------------------------------------------------------------
# 4. Alice vs Bob key comparison
# ---------------------------------------------------------------------------
def plot_alice_bob_key(comp: pd.DataFrame, filename: str = "alice_bob_key.png") -> str:
    fig, ax = plt.subplots(figsize=(10, 2.8))
    ax.scatter(comp["position"], comp["alice_bit"] + 0.08, s=14, color=ACCENT, label="Alice")
    ax.scatter(comp["position"], comp["bob_bit"] - 0.08, s=14, color=RED, marker="x", label="Bob")
    mismatches = comp[~comp["match"]]
    if not mismatches.empty:
        ax.scatter(mismatches["position"], mismatches["alice_bit"], s=70,
                   facecolors="none", edgecolors="black", label="Mismatch")
    ax.set_yticks([0, 1])
    ax.set_ylim(-0.5, 1.5)
    ax.set_xlabel("Sifted key position")
    ax.set_ylabel("Bit value")
    ax.set_title("Alice vs Bob sifted key")
    ax.legend(ncol=3, fontsize=8)
    return _save(fig, filename)


# ---------------------------------------------------------------------------
# 5. Basis distribution
# ---------------------------------------------------------------------------
def plot_basis_distribution(basis_df: pd.DataFrame, filename: str = "basis_distribution.png") -> str:
    alice_z = int((basis_df["alice_basis"] == "Z").sum())
    alice_x = int((basis_df["alice_basis"] == "X").sum())
    bob_z = int((basis_df["bob_basis"] == "Z").sum())
    bob_x = int((basis_df["bob_basis"] == "X").sum())

    groups = ["Alice", "Bob"]
    z_vals = [alice_z, bob_z]
    x_vals = [alice_x, bob_x]
    xpos = np.arange(len(groups))
    fig, ax = plt.subplots(figsize=(5.5, 3.8))
    ax.bar(xpos - 0.18, z_vals, width=0.36, label="Z basis", color=ACCENT)
    ax.bar(xpos + 0.18, x_vals, width=0.36, label="X basis", color=GREEN)
    ax.set_xticks(xpos)
    ax.set_xticklabels(groups)
    ax.set_ylabel("Number of qubits")
    ax.set_title("Basis choice distribution")
    ax.legend()
    return _save(fig, filename)


# ---------------------------------------------------------------------------
# 6. Sifted key distribution (0/1 balance)
# ---------------------------------------------------------------------------
def plot_sifted_key_distribution(
    alice_key: Sequence[int], bob_key: Sequence[int],
    filename: str = "sifted_key_distribution.png",
) -> str:
    fig, ax = plt.subplots(figsize=(5.5, 3.8))
    labels = ["Alice 0", "Alice 1", "Bob 0", "Bob 1"]
    vals = [
        int(np.sum(np.array(alice_key) == 0)) if len(alice_key) else 0,
        int(np.sum(np.array(alice_key) == 1)) if len(alice_key) else 0,
        int(np.sum(np.array(bob_key) == 0)) if len(bob_key) else 0,
        int(np.sum(np.array(bob_key) == 1)) if len(bob_key) else 0,
    ]
    ax.bar(labels, vals, color=[ACCENT, ACCENT, GREEN, GREEN], edgecolor="black", linewidth=0.5)
    for i, v in enumerate(vals):
        ax.text(i, v, str(v), ha="center", va="bottom", fontsize=8)
    ax.set_ylabel("Counts")
    ax.set_title("Sifted key bit distribution")
    return _save(fig, filename)


# ---------------------------------------------------------------------------
# 7. Noise impact
# ---------------------------------------------------------------------------
def plot_noise_impact(df: pd.DataFrame, filename: str = "noise_impact.png") -> str:
    ideal = df[~df["noise_on"]]["qber_percent"]
    noisy = df[df["noise_on"]]["qber_percent"]
    fig, ax = plt.subplots(figsize=(5.5, 3.8))
    data = [ideal.values, noisy.values]
    ax.boxplot(data, tick_labels=["Ideal channel", "Noisy channel"], showmeans=True)
    ax.axhline(QBER_THRESHOLD * 100, color=GREY, linestyle="--", label="Threshold")
    ax.set_ylabel("QBER (%)")
    ax.set_title("Noise impact on QBER")
    ax.legend()
    return _save(fig, filename)


# ---------------------------------------------------------------------------
# 8. Monte-Carlo box plot
# ---------------------------------------------------------------------------
def plot_monte_carlo(mc_df: pd.DataFrame, filename: str = "monte_carlo_qber.png") -> str:
    fig, ax = plt.subplots(figsize=(7.5, 4.2))
    probs = sorted(mc_df["eve_probability"].unique())
    data = [mc_df[mc_df["eve_probability"] == p]["qber_percent"].values for p in probs]
    ax.boxplot(data, tick_labels=[f"{int(p*100)}%" for p in probs], showmeans=True)
    ax.axhline(QBER_THRESHOLD * 100, color=GREY, linestyle="--", label=f"Threshold ({QBER_THRESHOLD*100:.0f}%)")
    ax.set_xlabel("Eve interception probability")
    ax.set_ylabel("QBER (%)")
    ax.set_title("Monte-Carlo QBER distribution per interception level")
    ax.legend()
    return _save(fig, filename)


# ---------------------------------------------------------------------------
# Plotly (interactive) helpers for Streamlit
# ---------------------------------------------------------------------------
def plotly_qber_bar(df: pd.DataFrame) -> go.Figure:
    colors = [GREEN if s else RED for s in df["secure"]]
    fig = go.Figure(
        go.Bar(
            x=df["scenario"],
            y=df["qber_percent"],
            marker_color=colors,
            text=[f"{v:.2f}%" for v in df["qber_percent"]],
            textposition="outside",
        )
    )
    fig.add_hline(y=QBER_THRESHOLD * 100, line_dash="dash", line_color="grey",
                  annotation_text=f"Threshold {QBER_THRESHOLD*100:.0f}%")
    fig.update_layout(
        title="Observed QBER by scenario",
        yaxis_title="QBER (%)",
        xaxis_title="Scenario",
        height=420,
        margin=dict(l=40, r=20, t=60, b=80),
    )
    return fig


def plotly_eve_vs_qber(summary: pd.DataFrame) -> go.Figure:
    x = (summary["eve_probability"] * 100).tolist()
    fig = go.Figure()
    fig.add_trace(
        go.Scatter(
            x=x,
            y=summary["mean_qber_percent"],
            error_y=dict(type="data", array=summary["std_qber_percent"]),
            mode="lines+markers",
            name="Observed mean QBER",
        )
    )
    fig.add_trace(
        go.Scatter(x=x, y=[v * 0.25 for v in x], mode="lines",
                   line=dict(dash="dash", color="firebrick"), name="Theory 25% x p")
    )
    fig.add_hline(y=QBER_THRESHOLD * 100, line_dash="dot", line_color="grey",
                  annotation_text=f"Threshold {QBER_THRESHOLD*100:.0f}%")
    fig.update_layout(
        title="QBER vs Eve interception probability",
        xaxis_title="Eve interception probability (%)",
        yaxis_title="QBER (%)",
        height=440,
    )
    return fig


def plotly_histogram(counts: Dict[str, int], title: str = "Measurement histogram") -> go.Figure:
    labels = sorted(counts.keys())
    fig = go.Figure(go.Bar(x=labels, y=[counts[k] for k in labels], text=[counts[k] for k in labels],
                           textposition="outside"))
    fig.update_layout(title=title, xaxis_title="Measured bit", yaxis_title="Counts", height=380)
    return fig


def plotly_basis_donut(basis_df: pd.DataFrame) -> go.Figure:
    counts = basis_df["alice_basis"].value_counts().to_dict()
    fig = go.Figure(go.Pie(labels=list(counts.keys()), values=list(counts.values()), hole=0.5))
    fig.update_layout(title="Alice basis distribution", height=380)
    return fig


def plotly_key_comparison(comp: pd.DataFrame) -> go.Figure:
    fig = go.Figure()
    fig.add_trace(go.Scatter(x=comp["position"], y=comp["alice_bit"], mode="markers",
                             marker=dict(size=5), name="Alice"))
    fig.add_trace(go.Scatter(x=comp["position"], y=comp["bob_bit"], mode="markers",
                             marker=dict(size=5, symbol="x"), name="Bob"))
    fig.update_layout(title="Alice vs Bob sifted key", xaxis_title="Position",
                      yaxis_title="Bit", height=380, yaxis=dict(tickmode="array", tickvals=[0, 1]))
    return fig
