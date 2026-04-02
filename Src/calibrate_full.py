#!/usr/bin/env python3

"""
SUMO-GA Calibration + Linear Regression Sensitivity Analysis
-----------------------------------------------------------
✔ GA calibration maintained
✔ Sensitivity analysis simplified to ONLY linear regression (no ANOVA, no OAT)
✔ Produces:
   - linear_sensitivity_results.csv  (all parameters)
   - linear_high_impact_parameters.csv  (only "more fluctuating" ones)
"""

import os
import traci
import random
import re
import numpy as np
import pandas as pd
from sklearn.linear_model import LinearRegression
from sklearn.preprocessing import StandardScaler  # === NEW ===
from deap import base, creator, tools
import warnings
warnings.filterwarnings("ignore")

# === CONSTANTS ===
BASE_ROU = "thisone.rou.xml"
TMP_ROU = "temp.rou.xml"
SUMO_CFG = "thisone.sumocfg"
SUMO_BINARY = "sumo-gui"
simulation_steps = 1800  # shorter for faster sampling

entry_edges = ["E0", "E3", "E4", "E18", "E12", "E11"]

PCU_MAP = {
    "car": 1.0, "bus": 2.5, "t_1": 2.0, "t_0": 0.5,
    "medium": 1.5, "DEFAULT_TAXITYPE": 1.0,
    "DEFAULT_BIKETYPE": 0.3, "DEFAULT_VEHTYPE": 1.0
}

# Parameter ranges for calibration (W99)
PARAM_RANGES = {
    "cc0": (0.5, 1.5),
    "cc1": (0.4, 1.0),
    "cc2": (3.0, 6.0),
    "cc3": (-2.0, -0.1),
    "cc4": (-0.25, -0.03),
    "cc5": (0.0, 0.7),
    "cc6": (1.5, 5.0),
    "cc7": (0.1, 0.6),
    "cc8": (0.1, 0.9),
    "cc9": (0.3, 1.5)
}

# === NEW: group parameters as "Car-following" / "Lane-changing" etc. ===
# For now all cc0–cc9 are car-following. When you add lane-change params,
# just extend this dict (e.g. "LaneChange": ["lcStrategic", ...]).
PARAM_GROUPS = {
    "CarFollowing": list(PARAM_RANGES.keys()),
    # "LaneChanging": ["<your_lane_change_param_1>", ...]  # add later
}

# quick reverse mapping param -> group name
PARAM_TO_GROUP = {}
for gname, plist in PARAM_GROUPS.items():
    for p in plist:
        PARAM_TO_GROUP[p] = gname


# === MODIFY ROUTE FILE ===
def modify_rou_file(individual):
    """
    Currently applies ONE common W99 car-following parameter set to all vTypes.
    If you later want different parameters per vehicle class (like Paul et al. did
    for each vehicle category), you can extend this function to:
      - split 'individual' into blocks per vehicle class
      - match specific <vType id="..."> lines and write different cc0–cc9 for each.
    """
    cc_attrs = ' '.join([f'cc{i}="{val:.3f}"' for i, val in enumerate(individual)])
    replacement = f' carFollowModel="W99" tau="1.2" {cc_attrs}'

    with open(BASE_ROU, "r") as base, open(TMP_ROU, "w") as temp:
        for line in base:
            if "<vType" in line:
                line = re.sub(r'cc\d+="[^"]+"', '', line)
                line = re.sub(r'carFollowModel="[^"]+"', '', line)
                line = re.sub(r'tau="[^"]+"', '', line)
                line = line.replace("/>", replacement + " />")
            temp.write(line)


# === RUN SUMO (PCU Only) ===
def run_sumo_simulation():
    cmd = [
        SUMO_BINARY, "-c", SUMO_CFG, "--route-files", TMP_ROU,
        "--start", "--quit-on-end", "--no-warnings", "--xml-validation", "never"
    ]

    flows = {edge: 0 for edge in entry_edges}

    try:
        traci.start(cmd)

        for _ in range(simulation_steps):
            traci.simulationStep()

            for veh in traci.vehicle.getIDList():
                edge = traci.vehicle.getRoadID(veh)
                if edge in entry_edges:
                    flows[edge] += PCU_MAP.get(traci.vehicle.getTypeID(veh), 1.0)

    except Exception as e:
        print("SUMO Error:", e)

    finally:
        if traci.isLoaded():
            traci.close()

    # convert to PCU/hour
    return np.mean([(flows[e] / simulation_steps) * 3600 for e in entry_edges])


# === FITNESS FUNCTION ===
def evaluate(individual):
    modify_rou_file(individual)
    return (run_sumo_simulation(),)


# === GENETIC ALGORITHM ===
# Protect against re-definition if script is imported multiple times
if not hasattr(creator, "FitnessMax"):
    creator.create("FitnessMax", base.Fitness, weights=(1.0,))
if not hasattr(creator, "Individual"):
    creator.create("Individual", list, fitness=creator.FitnessMax)

toolbox = base.Toolbox()

for p, bounds in PARAM_RANGES.items():
    toolbox.register(f"attr_{p}", random.uniform, *bounds)

toolbox.register(
    "individual",
    tools.initCycle,
    creator.Individual,
    tuple(toolbox.__getattribute__(f"attr_{p}") for p in PARAM_RANGES),
    n=1
)

toolbox.register("population", tools.initRepeat, list, toolbox.individual)
toolbox.register("mate", tools.cxBlend, alpha=0.5)
toolbox.register("mutate", tools.mutGaussian, mu=0, sigma=0.15, indpb=0.3)
toolbox.register("select", tools.selTournament, tournsize=5)
toolbox.register("evaluate", evaluate)


def run_ga():
    pop = toolbox.population(n=10)
    ngen = 5
    hof = tools.HallOfFame(1)

    for i in pop:
        i.fitness.values = toolbox.evaluate(i)

    for gen in range(ngen):
        print(f"GEN {gen+1}/{ngen}...")

        offspring = toolbox.select(pop, len(pop))
        offspring = list(map(toolbox.clone, offspring))

        for c1, c2 in zip(offspring[::2], offspring[1::2]):
            if random.random() < 0.7:
                toolbox.mate(c1, c2)
                del c1.fitness.values, c2.fitness.values

        for ind in offspring:
            if random.random() < 0.2:
                toolbox.mutate(ind)
                del ind.fitness.values

        for ind in offspring:
            if not ind.fitness.valid:
                ind.fitness.values = toolbox.evaluate(ind)

        pop[:] = offspring
        hof.update(pop)

    print("\nBest Calibrated Parameters:", hof[0])
    return hof[0]


# === LINEAR REGRESSION SENSITIVITY ===
def regression_sensitivity(best_params, fluctuating_threshold=0.5):
    """
    Like Paul et al.'s sensitivity step, this finds which parameters
    have the strongest effect on the output. Here we:
      - sample around the GA-calibrated best_params
      - standardize inputs
      - fit LinearRegression
      - interpret standardized coefficients as sensitivity
      - label "more fluctuating" parameters (>= fluctuating_threshold)
    """
    print("\n📊 Running Linear Regression Sensitivity...")

    samples = []
    labels = []

    # Collect dataset by random sampling within bounds
    for _ in range(30):  # number of test samples
        test = best_params.copy()

        # Randomly perturb parameters by ±20%
        for i, (p, bounds) in enumerate(PARAM_RANGES.items()):
            variation = random.uniform(-0.2, 0.2)
            test[i] = max(min(test[i] * (1 + variation), bounds[1]), bounds[0])

        modify_rou_file(test)
        cap = run_sumo_simulation()

        samples.append(test)
        labels.append(cap)

    samples = np.array(samples)
    labels = np.array(labels)

    # === NEW: standardize parameters before regression ===
    scaler = StandardScaler()
    X_scaled = scaler.fit_transform(samples)

    model = LinearRegression()
    model.fit(X_scaled, labels)

    coefs = model.coef_
    abs_coefs = np.abs(coefs)
    max_abs = abs_coefs.max() if abs_coefs.max() > 0 else 1.0
    impact_score = abs_coefs / max_abs  # 0–1 measure of sensitivity

    # === NEW: classify impact levels (fluctuation levels) ===
    def impact_label(score):
        if score >= 0.80:
            return "Very High"
        elif score >= 0.50:
            return "High"
        elif score >= 0.20:
            return "Medium"
        elif score >= 0.05:
            return "Low"
        else:
            return "Negligible"

    param_names = list(PARAM_RANGES.keys())
    groups = [PARAM_TO_GROUP.get(p, "Other") for p in param_names]

    results = pd.DataFrame({
        "Parameter": param_names,
        "Group": groups,                       # CarFollowing / LaneChanging / etc.
        "Coeff": coefs,
        "AbsCoeff": abs_coefs,
        "ImpactScore_0to1": impact_score,      # relative sensitivity
        "ImpactLevel": [impact_label(s) for s in impact_score]
    }).sort_values(by="ImpactScore_0to1", ascending=False)

    # Save full sensitivity table
    results.to_csv("linear_sensitivity_results.csv", index=False)

    # Save only "more fluctuating" (high impact) parameters
    high_impact = results[results["ImpactScore_0to1"] >= fluctuating_threshold]
    high_impact.to_csv("linear_high_impact_parameters.csv", index=False)

    print("\n📁 Saved → linear_sensitivity_results.csv")
    print("📁 Saved → linear_high_impact_parameters.csv (high-impact / more fluctuating only)\n")
    print(results)

    if not high_impact.empty:
        print("\n🔥 Parameters with more fluctuation (high impact on output):")
        print(high_impact[["Parameter", "Group", "ImpactLevel", "ImpactScore_0to1"]])

    return results


# === MAIN ===
if __name__ == "__main__":
    print("🚀 Running GA Calibration...")
    best = run_ga()

    print("\n🔍 Running Sensitivity Analysis...")
    regression_sensitivity(best)

    print("\n✔ Complete")
