import os
import sys
import traci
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

sumo_cfg = r"C:\Users\rushi\Downloads\roundabout\thisone.sumocfg"

# Launch headless SUMO (not GUI)
sumo_cmd = [
    "sumo",
    "-c", sumo_cfg,
    "--step-length", "1.0",
    "--seed", "42",
    "--no-warnings", "true",
    "--start"
]

# ===============================
# Step 2: Start Simulation
# ===============================
print("🚀 Launching SUMO...")
traci.start(sumo_cmd)
print("✅ Connected to TraCI successfully.")

# ===============================
# Step 3: Track vehicle
# ===============================
vehicle_id = "veh1"  # vehicle ID from .rou.xml
step = 0
total_speed = 0.0
speed_count = 0

while traci.simulation.getMinExpectedNumber() > 0:
    traci.simulationStep()
    step += 1

    if vehicle_id in traci.vehicle.getIDList():
        speed = traci.vehicle.getSpeed(vehicle_id)
        total_speed += speed
        speed_count += 1
        print(f"Step {step:4d} → Vehicle {vehicle_id} speed = {speed:.2f} m/s")

traci.close()
print("\n✅ Simulation finished.")

if speed_count > 0:
    avg_speed = total_speed / speed_count
    print(f"🚘 Average speed of {vehicle_id}: {avg_speed:.2f} m/s")
else:
    print(f"⚠️ Vehicle {vehicle_id} not found in simulation or never moved.")
