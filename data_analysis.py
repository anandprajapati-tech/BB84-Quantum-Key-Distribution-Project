"""
data_analysis.py
================
Turn the raw BB84 experiment records into tidy pandas DataFrames and save
them as CSV/JSON for the reports, the Streamlit downloads and the notebook.

No value here is hard-coded: every number comes from an executed
simulation run.
"""

from __future__ import annotations

import os
from typing import Dict, List, Sequence

import numpy as np
import pandas as pd

from config import RESULTS_DIR, EVE_PROBABILITY_LEVELS
from utils import save_json


# ---------------------------------------------------------------------------
# Single-run summaries
# ---------------------------------------------------------------------------
def scenario_label(res: Dict[str, object]) -> str:
    """Human readable label for one experiment record."""
    cfg = res["config"]
    parts = []
    if cfg["eve_on"] and cfg["eve_probability"] > 0:
        parts.append(f"Eve {int(round(cfg['eve_probability'] * 100))}%")
    else:
        parts.append("No Eve")
    if cfg["noise_on"]:
        parts.append("Noisy")
    else:
        parts.append("Ideal")
    return " | ".join(parts)


def scenario_row(res: Dict[str, object]) -> Dict[str, object]:
    """Flatten one experiment record into a single DataFrame row."""
    cfg = res["config"]
    return {
        "scenario": scenario_label(res),
        "num_qubits": cfg["num_qubits"],
        "seed": cfg["seed"],
        "eve_on": cfg["eve_on"],
        "eve_probability": cfg["eve_probability"],
        "eve_actual_rate": round(float(res["eve_actual_rate"]), 4),
        "noise_on": cfg["noise_on"],
        "depolarizing_p": cfg["depolarizing_p"],
        "readout_error_p": cfg["readout_error_p"],
        "sifted_length": int(res["sifted_length"]),
        "sifting_ratio": round(float(res["sifting_ratio"]), 4),
        "errors_in_sifted": int(res["errors_in_sifted"]),
        "error_rate_in_sifted": round(float(res["error_rate_in_sifted"]), 4),
        "checked_bits": int(res["checked_bits"]),
        "mismatching_bits": int(res["mismatching_bits"]),
        "qber_percent": round(float(res["qber_percent"]), 3),
        "threshold_percent": round(float(res["threshold_percent"]), 2),
        "secure": bool(res["secure"]),
        "final_key_length": int(res["final_key_length"]),
    }


def scenario_dataframe(results: Sequence[Dict[str, object]]) -> pd.DataFrame:
    """Build a DataFrame with one row per experiment scenario."""
    return pd.DataFrame([scenario_row(r) for r in results])


# ---------------------------------------------------------------------------
# QBER / interception / key-comparison tables
# ---------------------------------------------------------------------------
def qber_dataframe(results: Sequence[Dict[str, object]]) -> pd.DataFrame:
    """QBER focused table."""
    rows = []
    for r in results:
        rows.append(
            {
                "scenario": scenario_label(r),
                "checked_bits": int(r["checked_bits"]),
                "matching_bits": int(r["matching_bits"]),
                "mismatching_bits": int(r["mismatching_bits"]),
                "qber_percent": round(float(r["qber_percent"]), 3),
                "threshold_percent": round(float(r["threshold_percent"]), 2),
                "secure": bool(r["secure"]),
                "verdict": r["verdict"],
            }
        )
    return pd.DataFrame(rows)


def interception_dataframe(results: Sequence[Dict[str, object]]) -> pd.DataFrame:
    """Eve interception vs. observed disturbance table."""
    rows = []
    for r in results:
        rows.append(
            {
                "eve_probability": float(r["eve_probability"]),
                "eve_intercepted_count": int(r["eve_intercepted_count"]),
                "eve_actual_rate": round(float(r["eve_actual_rate"]), 4),
                "sifted_length": int(r["sifted_length"]),
                "errors_in_sifted": int(r["errors_in_sifted"]),
                "full_key_qber_percent": round(float(r["full_key_qber"]) * 100, 3),
                "sample_qber_percent": round(float(r["qber_percent"]), 3),
                "secure": bool(r["secure"]),
            }
        )
    return pd.DataFrame(rows)


def alice_bob_comparison_dataframe(res: Dict[str, object], limit: int | None = None) -> pd.DataFrame:
    """Position-by-position comparison of Alice's and Bob's sifted keys."""
    a = res["alice_sifted_key"]
    b = res["bob_sifted_key"]
    n = len(a) if limit is None else min(limit, len(a))
    return pd.DataFrame(
        {
            "position": list(range(n)),
            "alice_bit": [int(x) for x in a[:n]],
            "bob_bit": [int(x) for x in b[:n]],
            "match": [int(x) == int(y) for x, y in zip(a[:n], b[:n])],
        }
    )


def basis_dataframe(res: Dict[str, object]) -> pd.DataFrame:
    """Per-qubit basis choices for Alice, Bob (and Eve when present)."""
    alice = res["alice_bases"]
    bob = res["bob_bases"]
    eve = res.get("eve_bases")
    data = {
        "position": list(range(len(alice))),
        "alice_basis": alice,
        "bob_basis": bob,
        "match": [a == b for a, b in zip(alice, bob)],
    }
    if eve is not None:
        data["eve_basis"] = [x if x is not None else "-" for x in eve]
    return pd.DataFrame(data)


# ---------------------------------------------------------------------------
# Monte-Carlo aggregation
# ---------------------------------------------------------------------------
def monte_carlo_dataframe(records: Sequence[Dict[str, object]]) -> pd.DataFrame:
    """Raw Monte-Carlo records (one row per trial)."""
    return pd.DataFrame(records)


def monte_carlo_summary(df: pd.DataFrame) -> pd.DataFrame:
    """Aggregate Monte-Carlo records per interception probability."""
    grouped = df.groupby("eve_probability")
    summary = grouped.agg(
        trials=("qber_percent", "count"),
        mean_qber_percent=("qber_percent", "mean"),
        std_qber_percent=("qber_percent", "std"),
        mean_errors=("errors_in_sifted", "mean"),
        mean_sifted_length=("sifted_length", "mean"),
        detection_frequency=("detected", "mean"),
    ).reset_index()
    summary["std_qber_percent"] = summary["std_qber_percent"].fillna(0.0)
    return summary.round(4)


# ---------------------------------------------------------------------------
# Persistence
# ---------------------------------------------------------------------------
def save_dataframe(df: pd.DataFrame, filename: str) -> str:
    """Save a DataFrame as CSV inside the results folder."""
    path = os.path.join(RESULTS_DIR, filename)
    df.to_csv(path, index=False)
    return path


def save_results_json(data: Dict[str, object], filename: str = "simulation_results.json") -> str:
    """Save a JSON record inside the results folder."""
    return save_json(data, os.path.join(RESULTS_DIR, filename))


def summary_metrics(results: Sequence[Dict[str, object]]) -> pd.DataFrame:
    """Small key/value metrics table used in the report and app."""
    if not results:
        return pd.DataFrame(columns=["metric", "value"])
    base = results[0]
    metrics = [
        ("Number of qubits per run", base["config"]["num_qubits"]),
        ("Random seed", base["config"]["seed"]),
        ("Average sifted key length", round(float(np.mean([r["sifted_length"] for r in results])), 2)),
        ("Average sifting ratio", round(float(np.mean([r["sifting_ratio"] for r in results])), 4)),
        ("Average QBER (%)", round(float(np.mean([r["qber_percent"] for r in results])), 3)),
        ("Scenarios evaluated", len(results)),
    ]
    return pd.DataFrame(metrics, columns=["metric", "value"])
