# 🚦 SUMO-Based Roundabout Capacity Analysis & Calibration  
### 📌 IIT Roorkee Research Internship Project

This project was developed during my research internship at **IIT Roorkee (SUMO SafeTRIP Lab)**. It focuses on simulating real-world traffic conditions at a roundabout and improving simulation accuracy using optimization and machine learning techniques.

---

## 🔍 Overview

Urban traffic congestion is a major challenge, especially at intersections like roundabouts. This project aims to:

- Simulate realistic traffic flow using SUMO
- Calibrate car-following behavior (Wiedemann-99 model)
- Analyze how different parameters impact traffic performance
- Estimate roundabout capacity using standard IRC formulas

---
## 📁 Repository Structure

```
IIT_Roorkee-Research-Internship/
│
├── src/                          # 🔧 Source code (main logic)
│   ├── ga_calibration.py
│   ├── capacity_analysis.py
│   ├── traci_simulation.py
│
├── data/                         # 📥 Input files (SUMO configs)
│   ├── thisone.net.xml
│   ├── thisone.rou.xml
│   ├── temp.rou.xml
│   ├── thisone.sumocfg
│   ├── thisone.netecfg
│   ├── ssam_input.trj
│
├── results/                      # 📊 Output results
│   ├── Best_parameters_Values.txt
│   ├── linear_sensitivity_results.csv
│   ├── linear_high_impact_parameters.csv
│
├── images/                       # 🖼️ Visuals (for README)
│   ├── roundabout.png
│   ├── simulation1.png
│   ├── simulation2.png
│   ├── ErrorVsGen.png
│
├── README.md
├── requirements.txt
├── .gitignore
└── LICENSE (optional)
```

## 🎯 Objectives

- Perform realistic traffic simulation using SUMO
- Optimize driver behavior parameters using Genetic Algorithm (GA)
- Conduct sensitivity analysis using Linear Regression
- Compare simulated capacity with IRC-based theoretical capacity

---

## ⚙️ Tech Stack

- **Python**
- **SUMO (Simulation of Urban Mobility)**
- **TraCI API** (for simulation control)
- **DEAP** (Genetic Algorithm)
- **Scikit-learn** (Machine Learning)
- **NumPy & Pandas** (Data Processing)

---

## 🧠 Methodology

### 1️⃣ Traffic Simulation
- Built a roundabout network using SUMO
- Defined vehicle flows and routes
- Simulated traffic under realistic conditions

---

### 2️⃣ Genetic Algorithm Calibration
- Used **DEAP framework**
- Optimized Wiedemann-99 (W99) parameters:
  - `cc0` to `cc9`
- Objective: Maximize simulation accuracy and realistic traffic behavior

---

### 3️⃣ Sensitivity Analysis
- Applied **Linear Regression**
- Identified parameters with highest impact on traffic flow
- Standardized features using `StandardScaler`

---

### 4️⃣ Capacity Estimation
- Calculated:
  - Simulated capacity (from SUMO)
  - IRC-based theoretical capacity
- Compared both to evaluate model performance

---

## 📊 Key Features

- 🚀 Automated large-scale traffic simulations using TraCI  
- 🧬 Genetic Algorithm-based parameter optimization  
- 📉 Regression-based sensitivity analysis  
- 🔁 Realistic roundabout traffic modeling  
- 📊 Data-driven evaluation of traffic performance  

---

## 📈 Results

- ✅ Optimized W99 parameters significantly improved simulation accuracy  
- ✅ Identified high-impact parameters affecting traffic flow  
- ✅ Achieved realistic modeling of roundabout capacity  
- ✅ Enabled better understanding of traffic dynamics  

---

## 📁 Project Structure
