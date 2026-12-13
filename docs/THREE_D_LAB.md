# LEARNVERSE — Interactive 3D Learning Laboratory (Prompt 03)

## 1. Architecture & Components

- **Simulation Catalog & Local Math Engine**: `frontend/src/engines/simulation/simulationCatalog.ts`
- **3D WebGL Renderer**: `frontend/src/engines/visualization/LabThreeEngine.tsx`
  - **Physics & Astronomy Scenes**: `frontend/src/engines/visualization/scenes/PhysicsAstronomyScenes.tsx`
  - **Chemistry, Math, Biology & CS Scenes**: `frontend/src/engines/visualization/scenes/ChemMathBioCsScenes.tsx`
- **2D Fallback Schematic Renderer**: `frontend/src/engines/visualization/Lab2DFallback.tsx`
- **Laboratory Workspace UI**: `frontend/src/features/laboratory/LaboratoryPage.tsx`
- **Backend Authoritative Calculation & State API**: `backend/app/api/routes/laboratory.py`, `backend/app/engines/simulation_engine.py`

## 2. 15 Interactive Educational Simulations

| Domain | Slug | Interactive Parameters | Scientific / Math Basis |
| :--- | :--- | :--- | :--- |
| Physics | `orbital-kepler-sandbox` | Time Scale, Outer Inclination, Stellar Mass, Eccentricity | Kepler's Third Law & Vis-Viva Equation |
| Physics | `projectile-motion-lab` | Launch Speed, Angle, Gravity `g`, Height `y0` | Constant-`g` Parabolic Kinematics |
| Physics | `simple-harmonic-oscillator` | Mass `m`, Spring `k`, Amplitude `A`, Damping `c` | Hookean ODE + Underdamped Envelope |
| Physics | `electric-circuit-rc` | Voltage `Vs`, Resistance `R`, Capacitance `C`, Time `t` | Ohm's Law & Exponential RC Transients |
| Astronomy | `solar-system-orrery` | Rate (`yr/s`), Ecliptic Camera Tilt | `T^2 = a^3` Scaled Planetary Orbits |
| Astronomy | `lunar-phases-eclipse` | Phase Angle `phi`, Orbital Nodal Tilt | `(1 - cos(phi))/2` Illumination & Syzygy |
| Chemistry | `molecular-geometry-explorer` | Rotation Speed, Bond Scale, VSEPR Preset (`CH4`, `NH3`, `BF3`, `CO2`) | VSEPR Electron Repulsion Geometries |
| Chemistry | `bohr-atomic-orbitals` | Atomic Number `Z` (`1..10`), Orbit Animation Speed | Hydrogenic Shell Energy & Capacity (`2n^2`) |
| Mathematics | `harmonic-wave-surface` | Wavenumber `k`, Amplitude `A`, Dual-Source Separation | Damped Single/Dual Scalar Wave Superposition |
| Mathematics | `derivative-tangent-explorer` | Curvature `alpha`, `beta`, Point `x0`, Step `h` | SymPy Exact Partial Derivatives vs. Secant |
| Mathematics | `matrix-linear-transform` | `scaleX`, `scaleY`, `shearXY`, `yawDeg` | `3x3` Matrix Basis Transform & `det(A)` Volume |
| Biology | `dna-double-helix` | Base Pairs, Twist/Step, Spin Rate | B-DNA Rise (`0.34 nm`) & Helical Pitch |
| Biology | `neuron-action-potential` | Stimulus Depolarization (`mV`), Myelin Factor | `-55 mV` All-or-None Threshold & Conduction |
| Computer Science | `binary-search-tree-3d` | Target Search Key, Branch Spread | BST Search Trace & `O(log n)` Comparisons |
| Computer Science | `neural-network-forward` | `x1`, `x2`, `w1`, `w2`, `bias` | Forward Pass `z = w1*x1 + w2*x2 + b` & Sigmoid |

## 3. Controls, Accessibility & Fallback

- **Viewport Toolbar**: Orbit, zoom, pan, **Reset Camera**, **Pause/Resume**, **Step** (`+0.25s`), **Reset** parameters, toggle **Labels**, **Fullscreen**, and manual/automatic **2D Schematic Fallback** when WebGL context is unavailable.
- **Responsive Mobile Layout**: Touch drag/pinch via `OrbitControls` (`touch-none`), no horizontal overflow at `390x844`.
