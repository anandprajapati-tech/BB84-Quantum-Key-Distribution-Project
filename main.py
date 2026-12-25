"""
main.py
=======
Command-line entry point that runs the full BB84 experiment suite and
generates every data file, figure and circuit diagram used by the project.

Usage
-----
    python main.py                # run everything with default settings
    python main.py --qubits 600   # override the number of qubits
    python main.py --quick        # smaller/faster run for a quick check

Everything produced here is real simulation output.
"""

from __future__ import annotations

import argparse
import os
import time
from typing import Dict, List

from config import (
    ExperimentConfig,
    EVE_PROBABILITY_LEVELS,
    DEFAULT_MONTE_CARLO_TRIALS,
    DEFAULT_MONTE_CARLO_QUBITS,
    FIGURES_DIR,
    ASSETS_DIR,
    DEFAULT_NUM_QUBITS,
    DEFAULT_SEED,
)
from bb84_protocol import BB84Protocol
from quantum_simulation import run_bb84_experiment, run_monte_carlo, run_measurement_histogram
import data_analysis as da
import visualization as viz
from quantum_circuits import draw_circuit
from utils import save_json


# ---------------------------------------------------------------------------
# Scenario experiments
# ---------------------------------------------------------------------------
def run_scenarios(num_qubits: int, seed: int) -> List[Dict[str, object]]:
    """Run the four headline scenarios used in the report and dashboard."""
    scenarios = [
        ExperimentConfig(num_qubits=num_qubits, seed=seed, eve_on=False, noise_on=False),
        ExperimentConfig(num_qubits=num_qubits, seed=seed, eve_on=True,
                         eve_probability=1.0, noise_on=False),
        ExperimentConfig(num_qubits=num_qubits, seed=seed, eve_on=True,
                         eve_probability=0.5, noise_on=False),
        ExperimentConfig(num_qubits=num_qubits, seed=seed, eve_on=False, noise_on=True),
        ExperimentConfig(num_qubits=num_qubits, seed=seed, eve_on=True,
                         eve_probability=1.0, noise_on=True),
    ]
    results = []
    for cfg in scenarios:
        t0 = time.time()
        res = run_bb84_experiment(cfg)
        res["runtime_seconds"] = round(time.time() - t0, 3)
        results.append(res)
    return results


def run_interception_sweep(num_qubits: int, seed: int) -> List[Dict[str, object]]:
    """Run one experiment for every interception probability level."""
    results = []
    for p in EVE_PROBABILITY_LEVELS:
        cfg = ExperimentConfig(num_qubits=num_qubits, seed=seed + int(p * 100),
                               eve_on=p > 0, eve_probability=p)
        results.append(run_bb84_experiment(cfg))
    return results


# ---------------------------------------------------------------------------
# Figure generation
# ---------------------------------------------------------------------------
def generate_figures(scenarios, intercept_results, mc_df, mc_summary, base_result) -> List[str]:
    """Create every PNG chart and return their paths."""
    paths: List[str] = []
    scen_df = da.scenario_dataframe(scenarios)

    paths.append(viz.plot_qber_comparison(scen_df))
    paths.append(viz.plot_eve_vs_qber(mc_summary))
    paths.append(viz.plot_alice_bob_key(da.alice_bob_comparison_dataframe(base_result, limit=200)))
    paths.append(viz.plot_basis_distribution(da.basis_dataframe(base_result)))
    paths.append(viz.plot_sifted_key_distribution(
        base_result["alice_sifted_key"], base_result["bob_sifted_key"]))
    paths.append(viz.plot_noise_impact(scen_df))
    paths.append(viz.plot_monte_carlo(mc_df))

    # measurement histograms (agreeing vs mismatched basis)
    hist_agree = run_measurement_histogram(1, "Z", "Z", shots=1024)
    hist_disagree = run_measurement_histogram(1, "Z", "X", shots=1024)
    paths.append(viz.plot_measurement_histogram(
        hist_agree, "histogram_agreeing_basis.png", "Z-encoded |1> measured in Z basis"))
    paths.append(viz.plot_measurement_histogram(
        hist_disagree, "histogram_mismatched_basis.png", "Z-encoded |1> measured in X basis"))

    with_eve = next((r for r in intercept_results if r["eve_probability"] == 1.0), base_result)
    paths.append(viz.plot_alice_bob_key(
        da.alice_bob_comparison_dataframe(with_eve, limit=200), "alice_bob_key_with_eve.png"))
    return paths


def generate_circuit_diagrams() -> List[str]:
    """Draw real Qiskit circuit diagrams and save them as PNGs."""
    proto = BB84Protocol(ExperimentConfig(num_qubits=8, seed=1))
    examples = proto.example_circuits()
    paths = []
    for name, circuit in examples.items():
        path = os.path.join(ASSETS_DIR, f"circuit_{name}.png")
        drawn = draw_circuit(circuit, path)
        if drawn:
            paths.append(drawn)

    # A labelled example transmission circuit for Alice bit 1 in Z, Eve in X, Bob in Z
    full = BB84Protocol(ExperimentConfig(num_qubits=1, seed=1, eve_on=True,
                                         eve_probability=1.0)).build_circuits()[0]
    path = os.path.join(ASSETS_DIR, "circuit_full_transmission.png")
    drawn = draw_circuit(full, path)
    if drawn:
        paths.append(drawn)
    return paths


# ---------------------------------------------------------------------------
# Main
# ---------------------------------------------------------------------------
def main() -> None:
    parser = argparse.ArgumentParser(description="BB84 QKD experiment suite")
    parser.add_argument("--qubits", type=int, default=DEFAULT_NUM_QUBITS)
    parser.add_argument("--seed", type=int, default=DEFAULT_SEED)
    parser.add_argument("--trials", type=int, default=DEFAULT_MONTE_CARLO_TRIALS)
    parser.add_argument("--mc-qubits", type=int, default=DEFAULT_MONTE_CARLO_QUBITS)
    parser.add_argument("--quick", action="store_true", help="fast, smaller run")
    args = parser.parse_args()

    num_qubits = 120 if args.quick else args.qubits
    trials = 5 if args.quick else args.trials
    mc_qubits = 80 if args.quick else args.mc_qubits

    print("=" * 70)
    print("BB84 Quantum Key Distribution – experiment suite")
    print(f"qubits={num_qubits}  seed={args.seed}  trials={trials}  mc_qubits={mc_qubits}")
    print("=" * 70)

    t0 = time.time()
    print("\n[1/6] Running headline scenarios ...")
    scenarios = run_scenarios(num_qubits, args.seed)
    for r in scenarios:
        print(f"    {da.scenario_label(r):<22} sifted={r['sifted_length']:>4}  "
              f"QBER={r['qber_percent']:.2f}%  secure={r['secure']}")

    print("\n[2/6] Running interception sweep ...")
    intercept = run_interception_sweep(num_qubits, args.seed)
    for r in intercept:
        print(f"    Eve {int(r['eve_probability']*100):>3}%  QBER={r['qber_percent']:.2f}%  "
              f"full-key={r['full_key_qber']*100:.2f}%")

    print("\n[3/6] Running Monte-Carlo experiments ...")
    mc_records = run_monte_carlo(EVE_PROBABILITY_LEVELS, trials, mc_qubits, base_seed=args.seed)
    mc_df = da.monte_carlo_dataframe(mc_records)
    mc_summary = da.monte_carlo_summary(mc_df)
    print(mc_summary.to_string(index=False))

    print("\n[4/6] Saving datasets ...")
    base_result = scenarios[0]
    da.save_results_json({
        "scenarios": scenarios,
        "interception_sweep": [
            {k: v for k, v in r.items() if k not in ("alice_bits", "bob_results")} for r in intercept
        ],
        "monte_carlo_summary": mc_summary.to_dict(orient="records"),
    }, "simulation_results.json")
    da.save_dataframe(da.scenario_dataframe(scenarios), "simulation_results.csv")
    da.save_dataframe(da.qber_dataframe(scenarios), "qber_analysis.csv")
    da.save_dataframe(da.interception_dataframe(intercept), "interception_analysis.csv")
    da.save_dataframe(da.alice_bob_comparison_dataframe(base_result, limit=400),
                      "alice_bob_comparison.csv")
    da.save_dataframe(mc_df, "monte_carlo_results.csv")
    da.save_dataframe(mc_summary, "monte_carlo_summary.csv")
    print(f"    results saved to {os.path.dirname(da.save_dataframe(mc_df, 'monte_carlo_results.csv'))}")

    print("\n[5/6] Generating figures ...")
    fig_paths = generate_figures(scenarios, intercept, mc_df, mc_summary, base_result)
    for p in fig_paths:
        print(f"    {os.path.basename(p)}")

    print("\n[6/6] Drawing quantum circuit diagrams ...")
    circ_paths = generate_circuit_diagrams()
    for p in circ_paths:
        print(f"    {os.path.basename(p)}")

    print("\n" + "=" * 70)
    print(f"Done in {time.time() - t0:.1f}s")
    print(f"Figures : {FIGURES_DIR}")
    print(f"Assets  : {ASSETS_DIR}")
    print("=" * 70)


if __name__ == "__main__":
    main()
