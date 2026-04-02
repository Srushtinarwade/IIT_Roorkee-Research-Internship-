import os
import sys
import math
import traci
import xml.etree.ElementTree as ET
import random
import warnings
warnings.filterwarnings("ignore")

# ===============================
# Step 1: SUMO Setup
# ===============================
if "SUMO_HOME" in os.environ:
    tools = os.path.join(os.environ["SUMO_HOME"], "tools")
    sys.path.append(tools)
else:
    sys.exit("Please declare environment variable 'SUMO_HOME'")

# --- SUMO configuration paths ---
sumo_cfg = r"C:\Users\rushi\Downloads\roundabout\thisone.sumocfg"
rou_file = r"C:\Users\rushi\Downloads\roundabout\thisone.rou.xml"

# --- deterministic seed for reproducibility ---
random.seed(42)

sumo_cmd = [
    "sumo-gui",                 # use headless SUMO (faster, stable)
    "-c", sumo_cfg,
    "--step-length", "1.0",
    "--seed", "42",
    "--no-warnings", "true",
    "--start"
]

# ===============================
# Step 2: IRC Capacity Formula
# ===============================
def calculate_irc_capacity(Qc_circulating, Tc=1.6, Tf= 1.2):
    """Compute IRC capacity based on conflicting flow (veh/hr)."""
    if Tf <= 0:
        return 0.0
    A = 3600 / Tf
    B = (Tc - 0.5 * Tf) / 3600
    return A * math.exp(-B * Qc_circulating)

# ===============================
# Step 3: Read vehicles from .rou.xml
# ===============================
tree = ET.parse(rou_file)
root = tree.getroot()
vehicle_ids = [veh.get("id") for veh in root.findall("vehicle")]
print(f"✅ Total vehicles found in rou.xml: {len(vehicle_ids)}")

# ===============================
# Step 4: Define entry + conflict edges
# ===============================
entry_edges = ["E0", "E3", "E4", "E18", "E12", "E11"]
conflict_map = {
    "E0": ["E14"],
    "E3": ["E17"],
    "E4": ["E5"],
    "E18": ["E7"],
    "E12": ["E13"],
    "E11": ["E15"],
}

# ===============================
# Step 5: Run Simulation
# ===============================
duration = 3600  # 1 hour = 3600 steps (1s step length)
entry_prev = {e: set() for e in entry_edges}
entry_count = {e: 0 for e in entry_edges}
circ_prev = {e: set() for e in entry_edges}
circ_count = {e: 0 for e in entry_edges}

print("🚀 Launching SUMO simulation...")
traci.start(sumo_cmd)
print("Connected to TraCI successfully.")

for step in range(duration):
    traci.simulationStep()

    # --- Entry edge counting (unique vehicles) ---
    for e in entry_edges:
        try:
            cur = set(traci.edge.getLastStepVehicleIDs(e))
            new = cur - entry_prev[e]
            entry_count[e] += len(new)
            entry_prev[e] = cur
        except traci.TraCIException:
            continue

    # --- Conflicting (circulating) flow counting ---
    for entry, conf_edges in conflict_map.items():
        for ce in conf_edges:
            try:
                curc = set(traci.edge.getLastStepVehicleIDs(ce))
                newc = curc - circ_prev[entry]
                circ_count[entry] += len(newc)
                circ_prev[entry] = curc
            except traci.TraCIException:
                continue

traci.close()
print("✅ Simulation finished successfully.")

# ===============================
# Step 6: Calculate Flows
# ===============================
hrs = duration / 3600.0

# Simulated capacity (veh/hr)
sim_capacity = {e: round(entry_count[e] / hrs, 2) for e in entry_edges}
# Circulating conflicting flows (veh/hr)
circ_flow_hr = {e: round(circ_count[e] / hrs, 2) for e in entry_edges}
# IRC capacity
irc_capacity = {e: round(calculate_irc_capacity(circ_flow_hr[e]), 2) for e in entry_edges}

print("\n--- 🔢 Conflicting Flows (Qc) ---")
for e in entry_edges:
    print(f"{e}: Qc = {circ_flow_hr[e]:.2f} veh/hr")

# ===============================
# Step 7: Print Results
# ===============================
print("\n--- 🧮 Roundabout Capacity Results ---")
print(f"{'Entry Edge':<8} {'Simulated (veh/hr)':<22} {'Conflicting Flow (veh/hr)':<28} {'IRC Capacity (veh/hr)':<22}")
print("-" * 80)
for e in entry_edges:
    print(f"{e:<8} {sim_capacity[e]:<22} {circ_flow_hr[e]:<28} {irc_capacity[e]:<22}")
