# LEARNVERSE — Reusable Scientific Simulation Engine

## 1. Layer Separation

LEARNVERSE decouples scientific computation from 3D rendering and UI state:
1. **Metadata & Bounds (`SIMULATION_CATALOG`)**: Defines parameters (`min`, `max`, `default`, `step`, `unit`), equations, assumptions, simplifications, and learning objectives.
2. **Validation (`validate_simulation_params`)**: Enforces numeric finiteness and strict `[min, max]` parameter clamping on both frontend and FastAPI endpoints (`HTTP 422` on out-of-range backend input).
3. **Deterministic Calculation (`compute_simulation_results` / `computeLocalSimulation`)**: Evaluates exact closed-form kinematics, RC transients, orbital mechanics, VSEPR parameters, SymPy partial derivatives & matrix determinants, DNA pitch, threshold neurophysiology, BST comparisons, and MLP forward passes. LLMs are **never** used to estimate numeric outputs.
4. **3D Visual Layer (`LabThreeEngine`)**: Reads validated simulation parameters directly so meshes, trajectories, vectors, and telemetry labels always match numerical calculations.
5. **User Snapshot Persistence (`SimulationSavedState`)**: Authenticated users can save, reload, and delete parameter snapshots via `GET/POST /api/v1/simulations/{slug}/states` and `DELETE /api/v1/simulations/states/{state_id}`.

## 2. Running a Sample Simulation via API

```powershell
curl.exe -X POST http://127.0.0.1:8000/api/v1/simulations/projectile-motion-lab/calculate ^
  -H "Content-Type: application/json" ^
  -d "{\"parameters\":{\"velocity\":20,\"angle\":30,\"gravity\":10,\"height\":0}}"
```

Expected deterministic metrics: `Flight Time = 2.00 s`, `Maximum Height = 5.00 m`, `Horizontal Range = 34.64 m`.

## 3. Documented Simplifications

- **Projectile Motion**: Assumes uniform downward gravity `g` and zero aerodynamic drag/Magnus forces.
- **Keplerian & Solar Orbits**: Scale semi-major axes and years to keep inner/outer bodies visible simultaneously; third-body perturbations excluded.
- **Action Potential**: Uses a threshold trigger model (`-55 mV`) and saltatory speed multiplier rather than solving 4 coupled Hodgkin–Huxley ODEs per frame.
- **Bohr Atomic Orbitals**: Concentric quantized shells illustrate principal quantum number spacing and nuclear `Z` contraction; full `s/p/d` angular nodal orbitals remain a simplification note.
