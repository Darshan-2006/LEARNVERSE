"""Deterministic scientific simulation catalog and calculation engine (Prompt 03).

Separates:
1. Simulation metadata, equations, assumptions, simplifications, and parameter bounds.
2. Parameter validation against min/max/step rules.
3. Deterministic physics, astronomy, chemistry, mathematics (SymPy-backed), biology,
   and computer-science computation functions — never delegating numeric truth to LLMs.
"""

from __future__ import annotations

import math
from dataclasses import dataclass
from typing import Any

import sympy as sp

from app.core.exceptions import ValidationError


@dataclass(frozen=True, slots=True)
class SimulationParameterSpec:
    key: str
    label: str
    unit: str
    min_value: float
    max_value: float
    default: float
    step: float
    description: str


@dataclass(frozen=True, slots=True)
class SimulationDefinition:
    slug: str
    title: str
    domain: str
    subject_slug: str
    description: str
    equations: list[str]
    assumptions: list[str]
    simplifications: list[str]
    learning_objectives: list[str]
    related_questions: list[str]
    legend: list[dict[str, str]]
    parameters: list[SimulationParameterSpec]
    default_state: dict[str, Any]

    def parameters_schema_dict(self) -> dict[str, dict[str, Any]]:
        return {
            p.key: {
                "label": p.label,
                "unit": p.unit,
                "min": p.min_value,
                "max": p.max_value,
                "default": p.default,
                "step": p.step,
                "description": p.description,
            }
            for p in self.parameters
        }


def _p(
    key: str,
    label: str,
    unit: str,
    min_v: float,
    max_v: float,
    default: float,
    step: float,
    desc: str,
) -> SimulationParameterSpec:
    return SimulationParameterSpec(key, label, unit, min_v, max_v, default, step, desc)


SIMULATION_CATALOG: list[SimulationDefinition] = [
    SimulationDefinition(
        slug="orbital-kepler-sandbox",
        title="Keplerian Orbital Dynamics",
        domain="physics",
        subject_slug="physics",
        description=(
            "Inspect central-force elliptical orbits, orbital plane inclination, and "
            "vis-viva speed conservation around a central stellar mass."
        ),
        equations=[
            r"T = 2\pi \sqrt{\frac{a^3}{GM}}",
            r"v = \sqrt{GM\left(\frac{2}{r} - \frac{1}{a}\right)}",
            r"\mathbf{L} = \mathbf{r} \times \mathbf{p} = \text{const}",
        ],
        assumptions=[
            "Two-body central gravitational potential with central mass M >> m_planet.",
            "Negligible relativistic precession and third-body perturbations.",
        ],
        simplifications=[
            "Distances and orbital periods are scaled for interactive 3D viewport timing.",
            "Time-lapse speed scales angular progression uniformly.",
        ],
        learning_objectives=[
            "Connect semi-major axis a and stellar mass M to period T via Kepler's Law.",
            "Observe kinetic energy and speed peak at periapsis and drop at apoapsis.",
        ],
        related_questions=[
            "Why does doubling central stellar mass divide the period by sqrt(2)?",
            "How does conservation of angular momentum explain Kepler's Second Law?",
        ],
        legend=[
            {"color": "#f59e0b", "label": "Central Star (Gravitational Focus)"},
            {"color": "#0284c7", "label": "Inner Orbiting Body"},
            {"color": "#4f46e5", "label": "Inclined Outer Body"},
        ],
        parameters=[
            _p("speed", "Time Scale", "x", 0.2, 3.0, 1.0, 0.1, "Playback rate multiplier."),
            _p("inclination", "Outer Inclination", "deg", 0.0, 45.0, 14.0, 1.0, "Plane tilt."),
            _p("stellarMass", "Stellar Mass", "M_sun", 0.5, 3.0, 1.0, 0.1, "Mass ratio."),
            _p("eccentricity", "Inner Eccentricity", "", 0.0, 0.6, 0.28, 0.02, "Flattening e."),
        ],
        default_state={"speed": 1.0, "inclination": 14.0, "stellarMass": 1.0, "eccentricity": 0.28},
    ),
    SimulationDefinition(
        slug="projectile-motion-lab",
        title="Projectile Motion Kinematics",
        domain="physics",
        subject_slug="physics",
        description=(
            "Explore parabolic free-fall trajectories under uniform gravity by varying launch "
            "speed, angle, initial height, and gravitational acceleration."
        ),
        equations=[
            r"x(t) = v_0 \cos(\theta)\,t",
            r"y(t) = y_0 + v_0 \sin(\theta)\,t - \frac{1}{2}g t^2",
            r"H_{\max} = y_0 + \frac{(v_0 \sin\theta)^2}{2g}",
        ],
        assumptions=[
            "Constant downward gravitational acceleration g with zero aerodynamic drag.",
            "Flat local reference ground plane at y = 0 m.",
        ],
        simplifications=[
            "Wind resistance, Coriolis deflection, and Magnus spin lift are omitted.",
        ],
        learning_objectives=[
            "See independence of uniform horizontal speed and constant vertical g.",
            "Verify why 45 degrees maximizes range when launch elevation y_0 = 0.",
        ],
        related_questions=[
            "Why does launching from a cliff shift the optimal range angle below 45 degrees?",
            "What happens to horizontal velocity at the peak of the parabola?",
        ],
        legend=[
            {"color": "#2563eb", "label": "Predicted Parabolic Trajectory"},
            {"color": "#22d3ee", "label": "Projectile Mass & Velocity Vector"},
            {"color": "#f59e0b", "label": "Apex Height Marker"},
        ],
        parameters=[
            _p("velocity", "Launch Speed", "m/s", 5.0, 35.0, 18.0, 0.5, "Initial speed v_0."),
            _p("angle", "Launch Angle", "deg", 10.0, 85.0, 45.0, 1.0, "Elevation angle."),
            _p("gravity", "Gravity g", "m/s^2", 1.6, 20.0, 9.81, 0.2, "Field strength g."),
            _p("height", "Launch Height", "m", 0.0, 10.0, 1.0, 0.5, "Initial height y_0."),
        ],
        default_state={"velocity": 18.0, "angle": 45.0, "gravity": 9.81, "height": 1.0},
    ),
    SimulationDefinition(
        slug="simple-harmonic-oscillator",
        title="Simple Harmonic Spring-Mass Oscillator",
        domain="physics",
        subject_slug="physics",
        description=(
            "Analyze restoring Hooke forces, angular frequency, viscous damping, and continuous "
            "kinetic-potential energy exchange in a 3D spring system."
        ),
        equations=[
            r"m\ddot{x} + c\dot{x} + kx = 0",
            r"\omega_0 = \sqrt{\frac{k}{m}}, \quad T = \frac{2\pi}{\omega_0}",
            r"E_{\text{mech}}(0) = \frac{1}{2}kA^2",
        ],
        assumptions=[
            "Ideal Hookean spring with F = -kx within linear elastic regime.",
            "Linear viscous damping force -c v opposing instantaneous velocity.",
        ],
        simplifications=["Spring self-mass and coil surge waves are neglected."],
        learning_objectives=[
            "Compute natural frequency omega_0 and period T from mass m and stiffness k.",
            "Contrast underdamped vs. lightly damped energy decay.",
        ],
        related_questions=[
            "Why does quadrupling spring stiffness k double the oscillation frequency?",
            "Where during a cycle are kinetic and potential energy equal?",
        ],
        legend=[
            {"color": "#0891b2", "label": "Oscillating Mass Block"},
            {"color": "#94a3b8", "label": "Helical Hookean Spring"},
            {"color": "#22c55e", "label": "Equilibrium Reference Plane"},
        ],
        parameters=[
            _p("mass", "Mass m", "kg", 0.5, 10.0, 2.0, 0.25, "Oscillating block mass."),
            _p("stiffness", "Spring Constant k", "N/m", 2.0, 50.0, 18.0, 1.0, "Spring stiffness."),
            _p("amplitude", "Initial Amplitude A", "m", 0.3, 2.0, 1.2, 0.1, "Max displacement."),
            _p("damping", "Damping c", "kg/s", 0.0, 2.5, 0.15, 0.05, "Viscous damping."),
        ],
        default_state={"mass": 2.0, "stiffness": 18.0, "amplitude": 1.2, "damping": 0.15},
    ),
    SimulationDefinition(
        slug="electric-circuit-rc",
        title="Deterministic RC Electric Circuit",
        domain="physics",
        subject_slug="engineering",
        description=(
            "Simulate current flow, resistor power dissipation, RC time constant, and capacitor "
            "charging transients with deterministic circuit laws."
        ),
        equations=[
            r"I_{\text{peak}} = \frac{V_s}{R}, \quad \tau = R C",
            r"V_C(t) = V_s\left(1 - e^{-t/\tau}\right)",
            r"P_R(0) = \frac{V_s^2}{R}",
        ],
        assumptions=[
            "Ideal DC voltage source with zero internal resistance.",
            "Lumped linear resistor R and ideal capacitor C at constant temperature.",
        ],
        simplifications=["Parasitic wire inductance and leakage current are neglected."],
        learning_objectives=[
            "Relate voltage, current, and resistance via Ohm's Law in series transients.",
            "Understand the RC time constant tau = RC reaching 63.2% charge.",
        ],
        related_questions=[
            "Why does a capacitor reach 99.3% of supply voltage after 5 tau?",
            "How does doubling resistance R change initial charging current and tau?",
        ],
        legend=[
            {"color": "#ef4444", "label": "DC Voltage Battery Source"},
            {"color": "#f59e0b", "label": "Series Resistor R"},
            {"color": "#38bdf8", "label": "Parallel-Plate Capacitor C"},
        ],
        parameters=[
            _p("voltage", "Supply Voltage Vs", "V", 1.0, 24.0, 12.0, 0.5, "Ideal DC source EMF."),
            _p("resistance", "Resistance R", "ohm", 10.0, 1000.0, 120.0, 10.0, "Series R."),
            _p("capacitance", "Capacitance C", "mF", 0.5, 20.0, 4.0, 0.5, "Capacitance in mF."),
            _p("elapsedTime", "Elapsed Time t", "s", 0.0, 5.0, 0.5, 0.05, "Time after switch."),
        ],
        default_state={
            "voltage": 12.0,
            "resistance": 120.0,
            "capacitance": 4.0,
            "elapsedTime": 0.5,
        },
    ),
    SimulationDefinition(
        slug="solar-system-orrery",
        title="Inner & Outer Solar System Orrery",
        domain="astronomy",
        subject_slug="physics",
        description=(
            "Compare scaled heliocentric orbits of Mercury, Venus, Earth, Mars, and Jupiter using "
            "Kepler's Third Law period scaling."
        ),
        equations=[
            r"T_{\text{yr}} = a_{\text{AU}}^{3/2}",
            r"v_{\text{orb}} \approx \frac{29.78}{\sqrt{a_{\text{AU}}}}\ \text{km/s}",
        ],
        assumptions=["Coplanar near-circular orbits at mean semi-major axis distances."],
        simplifications=[
            "Radii and semi-major axes are logarithmically compressed for viewport visibility.",
        ],
        learning_objectives=[
            "Observe why inner planets sweep faster angular rates than gas giants.",
            "Verify Kepler's harmonic scaling between distance and orbital year.",
        ],
        related_questions=[
            "How much longer is Jupiter's orbital year at 5.20 AU compared to Earth at 1.00 AU?",
        ],
        legend=[
            {"color": "#fbbf24", "label": "Sun (1.0 M_sun)"},
            {"color": "#38bdf8", "label": "Earth (1.00 AU)"},
            {"color": "#f97316", "label": "Jupiter (5.20 AU)"},
        ],
        parameters=[
            _p("yearsPerSec", "Rate", "yr/s", 0.1, 2.5, 0.4, 0.1, "Earth years per second."),
            _p("axialTilt", "Ecliptic Tilt", "deg", 0.0, 45.0, 15.0, 1.0, "Presentation tilt."),
        ],
        default_state={"yearsPerSec": 0.4, "axialTilt": 15.0},
    ),
    SimulationDefinition(
        slug="lunar-phases-eclipse",
        title="Moon Phases & Eclipse Geometry",
        domain="astronomy",
        subject_slug="physics",
        description=(
            "Inspect how the Earth–Moon–Sun phase angle produces waxing/waning phases and why "
            "nodal alignment is required for lunar or solar eclipses."
        ),
        equations=[
            r"f_{\text{illum}}(\phi) = \frac{1 - \cos(\phi)}{2}",
            r"\text{Synodic Period } S \approx 29.53\ \text{days}",
        ],
        assumptions=["Parallel solar rays arriving along the +X heliocentric direction."],
        simplifications=[
            "Earth-Moon separation is compressed so phase and shadow remain visible together.",
        ],
        learning_objectives=[
            "Differentiate lunar viewing phases from eclipses caused by Earth's shadow.",
            "See why an inclined lunar orbit prevents eclipses every month.",
        ],
        related_questions=["Why does a full moon occur at phase angle 180 degrees?"],
        legend=[
            {"color": "#38bdf8", "label": "Earth"},
            {"color": "#cbd5e1", "label": "Moon (Orbital Phase)"},
            {"color": "#fbbf24", "label": "Solar Illumination Direction"},
        ],
        parameters=[
            _p("phaseAngle", "Phase Angle", "deg", 0.0, 360.0, 110.0, 5.0, "0=New, 180=Full."),
            _p("nodeTilt", "Lunar Plane Tilt", "deg", 0.0, 15.0, 5.1, 0.3, "Ecliptic tilt."),
        ],
        default_state={"phaseAngle": 110.0, "nodeTilt": 5.1},
    ),
    SimulationDefinition(
        slug="molecular-geometry-explorer",
        title="3D Molecular Geometry Explorer (VSEPR)",
        domain="chemistry",
        subject_slug="chemistry",
        description=(
            "Examine tetrahedral (CH4), trigonal pyramidal (NH3), trigonal planar (BF3), and "
            "linear (CO2) covalent structures, bond angles, and hybridization."
        ),
        equations=[
            r"\theta_{\text{tetra}} = \arccos\!\left(-\frac{1}{3}\right) \approx 109.47^\circ",
            r"\text{VSEPR Steric Number } = \text{Bond Pairs} + \text{Lone Pairs}",
        ],
        assumptions=["Equilibrium idealized gas-phase VSEPR bond angles."],
        simplifications=["Nuclei and electron domains rendered as ball-and-stick centers."],
        learning_objectives=[
            "Contrast 109.47 deg sp^3, 120 deg sp^2, and 180 deg sp hybrid geometries.",
            "Observe lone pair compression reducing H–N–H angle in NH3 to 107 deg.",
        ],
        related_questions=["Why is CO2 nonpolar despite having polar C=O bonds?"],
        legend=[
            {"color": "#334155", "label": "Central Atom"},
            {"color": "#e2e8f0", "label": "Bonded Ligands"},
            {"color": "#a855f7", "label": "Non-bonding Lone Pair (NH3)"},
        ],
        parameters=[
            _p("rotationSpeed", "Rotation Speed", "rad/s", 0.0, 2.0, 0.4, 0.05, "Spin rate."),
            _p("bondScale", "Bond Length Scale", "x", 0.7, 1.4, 1.0, 0.05, "Bond scaling."),
            _p("geometryPreset", "Molecule Preset", "", 1.0, 4.0, 1.0, 1.0, "1=CH4..4=CO2."),
        ],
        default_state={"rotationSpeed": 0.4, "bondScale": 1.0, "geometryPreset": 1.0},
    ),
    SimulationDefinition(
        slug="bohr-atomic-orbitals",
        title="Quantized Atomic Shells & Energy Levels",
        domain="chemistry",
        subject_slug="chemistry",
        description=(
            "Visualize electron shell radii, shell capacities, and quantized Bohr energy levels "
            "across elements Z = 1 (Hydrogen) through Z = 10 (Neon)."
        ),
        equations=[
            r"E_n = -\frac{13.6\,Z^2}{n^2}\ \text{eV}",
            r"r_n = \frac{n^2}{Z}\,a_0, \quad N_{\max}(n) = 2n^2",
        ],
        assumptions=["Quantized hydrogenic radial scaling used to show shell energy ordering."],
        simplifications=[
            "Multi-electron shielding and s/p angular lobes simplified into concentric shells.",
        ],
        learning_objectives=[
            "Inspect how nuclear charge Z pulls shells closer and lowers binding energy.",
            "Verify electron distribution across n=1 (2) and n=2 (8) shells.",
        ],
        related_questions=[
            "What photon energy is emitted when an electron drops from n=3 to n=2 in Hydrogen?",
        ],
        legend=[
            {"color": "#ef4444", "label": "Atomic Nucleus (Z Protons)"},
            {"color": "#38bdf8", "label": "Valence & Core Electrons"},
            {"color": "#64748b", "label": "Quantized Principal Shells (n=1,2)"},
        ],
        parameters=[
            _p("atomicNumber", "Atomic Number Z", "protons", 1.0, 10.0, 6.0, 1.0, "Z=1..10."),
            _p("orbitRate", "Orbital Animation", "x", 0.0, 2.5, 1.0, 0.1, "Electron speed."),
        ],
        default_state={"atomicNumber": 6.0, "orbitRate": 1.0},
    ),
    SimulationDefinition(
        slug="harmonic-wave-surface",
        title="Standing Wave & Dual-Source Interference",
        domain="mathematics",
        subject_slug="mathematics",
        description=(
            "Real-time 3D scalar wave surface z(x, y, t) showing constructive and destructive "
            "nodal interference from single or dual coherent wave sources."
        ),
        equations=[
            r"z = A e^{-\gamma r_1}\sin(kr_1 - \omega t) + A e^{-\gamma r_2}\sin(kr_2 - \omega t)",
            r"\lambda = \frac{2\pi}{k}",
        ],
        assumptions=["Linear wave superposition in a homogeneous isotropic 2D medium."],
        simplifications=["Boundary reflections at the mesh perimeter are neglected."],
        learning_objectives=[
            "Relate spatial wavenumber k to wavelength lambda = 2*pi/k.",
            "Toggle second coherent source to observe hyperbolic interference nodal lines.",
        ],
        related_questions=[
            "Why do nodal lines form where path difference |r1 - r2| equals (n+0.5)*lambda?",
        ],
        legend=[
            {"color": "#2563eb", "label": "Scalar Wave Displacement z(x, y, t)"},
            {"color": "#22d3ee", "label": "Primary Coherent Source"},
            {"color": "#a855f7", "label": "Secondary Source (when Separation > 0)"},
        ],
        parameters=[
            _p("frequency", "Wavenumber k", "rad/m", 0.5, 4.0, 1.6, 0.1, "Spatial frequency k."),
            _p("amplitude", "Amplitude A", "m", 0.2, 1.4, 0.75, 0.05, "Initial amplitude."),
            _p("sourceSeparation", "Dual Source Separation", "m", 0.0, 3.0, 1.6, 0.2, "Gap m."),
        ],
        default_state={"frequency": 1.6, "amplitude": 0.75, "sourceSeparation": 1.6},
    ),
    SimulationDefinition(
        slug="derivative-tangent-explorer",
        title="Derivatives, Secants & Tangent Plane (SymPy)",
        domain="mathematics",
        subject_slug="mathematics",
        description=(
            "Visualize how a secant chord approaches the instantaneous tangent line on "
            "z = alpha*x^2 + beta*y^2, backed by exact SymPy calculus."
        ),
        equations=[
            r"f(x, y) = \alpha x^2 + \beta y^2",
            r"\nabla f(x_0, y_0) = \left(2\alpha x_0,\; 2\beta y_0\right)",
            r"m_{\text{sec}}(h) = \frac{f(x_0 + h, y_0) - f(x_0, y_0)}{h}",
        ],
        assumptions=["Smooth polynomial scalar field f(x, y) over [-2.5, 2.5]^2."],
        simplifications=["Viewport clips surface height visually at finite domain edges."],
        learning_objectives=[
            "Observe secant error shrink linearly as step size h approaches zero.",
            "Compare gradient vector direction against saddle curvature alpha vs beta.",
        ],
        related_questions=[
            "What distinguishes a saddle point from a local minimum when grad(f) = 0?",
        ],
        legend=[
            {"color": "#38bdf8", "label": "Scalar Surface z = alpha*x^2 + beta*y^2"},
            {"color": "#f59e0b", "label": "Exact Tangent Line at (x0, y0)"},
            {"color": "#22c55e", "label": "Secant Point (x0 + h, y0)"},
        ],
        parameters=[
            _p("alpha", "X Curvature alpha", "", -0.8, 0.8, 0.4, 0.1, "x^2 curvature."),
            _p("beta", "Y Curvature beta", "", -0.8, 0.8, -0.3, 0.1, "y^2 curvature."),
            _p("x0", "Point x0", "", -1.5, 1.5, 0.8, 0.1, "Evaluation coordinate x0."),
            _p("stepH", "Secant Step h", "", 0.05, 1.2, 0.6, 0.05, "Finite-difference h."),
        ],
        default_state={"alpha": 0.4, "beta": -0.3, "x0": 0.8, "stepH": 0.6},
    ),
    SimulationDefinition(
        slug="matrix-linear-transform",
        title="3D Linear Matrix Transformations",
        domain="mathematics",
        subject_slug="mathematics",
        description=(
            "Deform the unit cube and standard basis vectors (i, j, k) through a 3x3 linear "
            "matrix combining X-scale, XY-shear, and Y-rotation to inspect det(A)."
        ),
        equations=[
            r"\mathbf{v}' = A\,\mathbf{v}, \quad V_{\text{image}} = |\det(A)|\,V_{\text{unit}}",
            r"\det(A) = s_x \cdot s_y",
        ],
        assumptions=["Linear transformation T(v) = A v fixing the origin."],
        simplifications=["Parameterized 3x3 matrix focuses on scale, shear, and Z-yaw."],
        learning_objectives=[
            "See how matrix columns give transformed basis vectors i', j', k'.",
            "Observe volume collapse to a lower-dimensional plane when det(A) = 0.",
        ],
        related_questions=[
            "Why does adding shear preserve determinant volume while stretching basis length?",
        ],
        legend=[
            {"color": "#ef4444", "label": "Transformed i-hat basis vector"},
            {"color": "#22c55e", "label": "Transformed j-hat basis vector"},
            {"color": "#38bdf8", "label": "Transformed Unit Parallelepiped"},
        ],
        parameters=[
            _p("scaleX", "X Scale (sx)", "", 0.0, 2.2, 1.4, 0.1, "0 makes matrix singular."),
            _p("scaleY", "Y Scale (sy)", "", 0.2, 2.2, 1.0, 0.1, "Scale along Y."),
            _p("shearXY", "XY Shear", "", -1.2, 1.2, 0.5, 0.1, "Shear entry A[0,1]."),
            _p("yawDeg", "Rotation around Z", "deg", -90.0, 90.0, 15.0, 5.0, "Yaw degrees."),
        ],
        default_state={"scaleX": 1.4, "scaleY": 1.0, "shearXY": 0.5, "yawDeg": 15.0},
    ),
    SimulationDefinition(
        slug="dna-double-helix",
        title="B-DNA Double Helix Architecture",
        domain="biology",
        subject_slug="biology",
        description=(
            "Inspect antiparallel sugar-phosphate backbones, complementary Watson–Crick A–T / G–C "
            "base pairs, twist per step (34.3 deg), and axial rise (0.34 nm)."
        ),
        equations=[
            r"\text{Length } L = (N_{\text{bp}} - 1) \times 0.34\ \text{nm}",
            r"\text{Helical Turns} = \frac{N_{\text{bp}} \times \theta_{\text{twist}}}{360^\circ}",
        ],
        assumptions=["Ideal canonical right-handed B-form DNA geometry (pitch ~3.4 nm)."],
        simplifications=[
            "Base pairs rendered as paired color-coded rungs rather than all-atom solvent rings.",
        ],
        learning_objectives=[
            "Verify Chargaff complementary base-pairing topology and double-helix pitch.",
            "Explore how base-pair twist changes helical turns per segment.",
        ],
        related_questions=["Why is B-DNA 10.5 base pairs per complete helical turn?"],
        legend=[
            {"color": "#38bdf8", "label": "5'->3' Sugar-Phosphate Backbone"},
            {"color": "#f472b6", "label": "3'->5' Complementary Backbone"},
            {"color": "#22c55e", "label": "Watson–Crick Base Pair Rungs"},
        ],
        parameters=[
            _p("basePairs", "Base Pairs", "bp", 8.0, 24.0, 14.0, 1.0, "Base-pair count."),
            _p("twistDeg", "Twist per Step", "deg", 20.0, 48.0, 34.3, 0.5, "Twist per bp."),
            _p("rotationSpeed", "Spin Rate", "rad/s", 0.0, 1.5, 0.35, 0.05, "Helix spin speed."),
        ],
        default_state={"basePairs": 14.0, "twistDeg": 34.3, "rotationSpeed": 0.35},
    ),
    SimulationDefinition(
        slug="neuron-action-potential",
        title="Neuron & Synaptic Action Potential",
        domain="biology",
        subject_slug="biology",
        description=(
            "Stimulate a myelinated axon with graded input currents to observe sub-threshold decay "
            "versus all-or-none action potential propagation across Nodes of Ranvier."
        ),
        equations=[
            r"V_{\text{peak}} \approx V_{\text{rest}} + \Delta V_{\text{spike}}",
            r"v_{\text{cond}} \propto \sqrt{d_{\text{axon}}} \times \text{myelination}",
        ],
        assumptions=["All-or-none threshold trigger at -55 mV from -70 mV resting potential."],
        simplifications=[
            "Phenomenological threshold and conduction velocity instead of full 4-ODE Hodgkin.",
        ],
        learning_objectives=[
            "Contrast graded sub-threshold stimuli from an all-or-none +30 mV spike.",
            "Observe how myelin sheath factor accelerates saltatory conduction.",
        ],
        related_questions=[
            "Why does stronger stimulus above threshold raise firing rate instead of height?",
        ],
        legend=[
            {"color": "#38bdf8", "label": "Soma & Dendrite Arbors"},
            {"color": "#fbbf24", "label": "Myelin Sheath & Action Impulse"},
            {"color": "#a855f7", "label": "Synaptic Axon Terminals"},
        ],
        parameters=[
            _p("stimulusMv", "Stimulus", "mV", 5.0, 35.0, 22.0, 1.0, "Fires when >= 15 mV."),
            _p("myelination", "Myelin Factor", "x", 1.0, 4.0, 2.5, 0.25, "Speed multiplier."),
        ],
        default_state={"stimulusMv": 22.0, "myelination": 2.5},
    ),
    SimulationDefinition(
        slug="binary-search-tree-3d",
        title="3D Binary Search Tree & Search Path",
        domain="computer-science",
        subject_slug="computer-science",
        description=(
            "Inspect hierarchical BST invariants (left < root < right), search probe steps for a "
            "target key, and balanced O(log n) depth."
        ),
        equations=[r"h_{\min}(N) = \lfloor \log_2 N \rfloor", r"C_{\text{lookup}} \le h + 1"],
        assumptions=["Fixed deterministic 11-node key set ordered by BST insertion sequence."],
        simplifications=["Illustrates static BST lookup path highlighting without AVL rotation."],
        learning_objectives=[
            "Trace recursive key comparisons from root to target in 3D spatial depth.",
            "Compare actual path length against theoretical minimum log2 height.",
        ],
        related_questions=["Why does inserting sorted keys sequentially degrade lookup to O(n)?"],
        legend=[
            {"color": "#38bdf8", "label": "Unvisited Tree Node"},
            {"color": "#fbbf24", "label": "Traversed Comparison Path"},
            {"color": "#22c55e", "label": "Target Key Found"},
        ],
        parameters=[
            _p("targetKey", "Search Key", "", 10.0, 90.0, 65.0, 5.0, "Numeric key to locate."),
            _p("spread", "Branch Spread", "x", 0.7, 1.5, 1.0, 0.05, "Horizontal spacing."),
        ],
        default_state={"targetKey": 65.0, "spread": 1.0},
    ),
    SimulationDefinition(
        slug="neural-network-forward",
        title="3D Neural Network Forward Pass",
        domain="computer-science",
        subject_slug="computer-science",
        description=(
            "Adjust neuron input features, synaptic weights, and bias in real time to observe "
            "hidden-layer activations, output confidence sigma(z), and edge weights."
        ),
        equations=[
            r"z = w_1 x_1 + w_2 x_2 + b",
            r"\sigma(z) = \frac{1}{1 + e^{-z}}",
        ],
        assumptions=["Deterministic 2 -> 3 -> 1 feedforward network with smooth sigmoid output."],
        simplifications=["Focuses on forward-pass math; backpropagation gradients omitted."],
        learning_objectives=[
            "Compute linear pre-activation z and non-linear sigmoid probability sigma(z).",
            "Observe positive excitatory vs. negative inhibitory edge weights visually.",
        ],
        related_questions=["What happens to sigmoid sensitivity when |z| grows very large?"],
        legend=[
            {"color": "#22c55e", "label": "Excitatory Connection (w > 0)"},
            {"color": "#ef4444", "label": "Inhibitory Connection (w < 0)"},
            {"color": "#38bdf8", "label": "Active Output Neuron sigma(z)"},
        ],
        parameters=[
            _p("x1", "Input Feature x1", "", -2.0, 2.0, 1.1, 0.1, "First input signal."),
            _p("x2", "Input Feature x2", "", -2.0, 2.0, -0.4, 0.1, "Second input signal."),
            _p("w1", "Weight w1", "", -3.0, 3.0, 1.8, 0.1, "Weight multiplying x1."),
            _p("w2", "Weight w2", "", -3.0, 3.0, -1.2, 0.1, "Weight multiplying x2."),
            _p("bias", "Bias b", "", -2.0, 2.0, 0.2, 0.1, "Decision boundary bias."),
        ],
        default_state={"x1": 1.1, "x2": -0.4, "w1": 1.8, "w2": -1.2, "bias": 0.2},
    ),
]

SIMULATIONS_BY_SLUG: dict[str, SimulationDefinition] = {s.slug: s for s in SIMULATION_CATALOG}


def validate_simulation_params(slug: str, raw_params: dict[str, Any] | None) -> dict[str, float]:
    """Validate and clamp user parameters cleanly against declared simulation bounds."""
    defn = SIMULATIONS_BY_SLUG.get(slug)
    if defn is None:
        raise ValidationError(f"Unknown simulation '{slug}'.")

    validated: dict[str, float] = {}
    incoming = raw_params or {}
    for p in defn.parameters:
        raw_val = incoming.get(p.key, p.default)
        try:
            num = float(raw_val)
        except (TypeError, ValueError) as exc:
            raise ValidationError(f"Parameter '{p.key}' must be numeric.") from exc
        if not math.isfinite(num):
            raise ValidationError(f"Parameter '{p.key}' must be finite.")
        if num < p.min_value or num > p.max_value:
            raise ValidationError(
                f"Parameter '{p.key}' ({num}) out of range [{p.min_value}, {p.max_value}]."
            )
        validated[p.key] = round(num, 6)
    return validated


def compute_simulation_results(slug: str, raw_params: dict[str, Any] | None) -> dict[str, Any]:
    """Compute authoritative deterministic outputs & SymPy-verified math where applicable."""
    params = validate_simulation_params(slug, raw_params)

    if slug == "orbital-kepler-sandbox":
        a_inner, a_outer = 2.5, 4.2
        m_ratio, e = params["stellarMass"], params["eccentricity"]
        t_inner = 2.0 * math.pi * math.sqrt((a_inner**3) / m_ratio)
        t_outer = 2.0 * math.pi * math.sqrt((a_outer**3) / m_ratio)
        v_peri = math.sqrt(m_ratio * (2.0 / (a_inner * (1.0 - e)) - 1.0 / a_inner))
        v_apo = math.sqrt(m_ratio * (2.0 / (a_inner * (1.0 + e)) - 1.0 / a_inner))
        return {
            "params": params,
            "outputs": [
                {
                    "label": "Inner Orbital Period",
                    "value": f"{t_inner:.2f} s_sc",
                    "numeric": round(t_inner, 4),
                },
                {
                    "label": "Outer Orbital Period",
                    "value": f"{t_outer:.2f} s_sc",
                    "numeric": round(t_outer, 4),
                },
                {
                    "label": "Periapsis Speed",
                    "value": f"{v_peri:.3f} AU/s",
                    "numeric": round(v_peri, 4),
                },
                {
                    "label": "Apoapsis Speed",
                    "value": f"{v_apo:.3f} AU/s",
                    "numeric": round(v_apo, 4),
                },
            ],
            "summary": "Vis-viva speed rises near periapsis; angular momentum stays invariant.",
        }

    if slug == "projectile-motion-lab":
        v0, theta_rad, g, y0 = (
            params["velocity"],
            math.radians(params["angle"]),
            params["gravity"],
            params["height"],
        )
        vx, vy0 = v0 * math.cos(theta_rad), v0 * math.sin(theta_rad)
        t_apex = vy0 / g
        max_height = y0 + (vy0**2) / (2.0 * g)
        t_flight = (vy0 + math.sqrt(vy0**2 + 2.0 * g * y0)) / g
        horiz_range = vx * t_flight
        impact_speed = math.sqrt(vx**2 + (vy0 - g * t_flight) ** 2)
        return {
            "params": params,
            "outputs": [
                {
                    "label": "Flight Time",
                    "value": f"{t_flight:.2f} s",
                    "numeric": round(t_flight, 4),
                },
                {
                    "label": "Maximum Height",
                    "value": f"{max_height:.2f} m",
                    "numeric": round(max_height, 4),
                },
                {
                    "label": "Horizontal Range",
                    "value": f"{horiz_range:.2f} m",
                    "numeric": round(horiz_range, 4),
                },
                {
                    "label": "Impact Speed",
                    "value": f"{impact_speed:.2f} m/s",
                    "numeric": round(impact_speed, 4),
                },
                {"label": "Time to Apex", "value": f"{t_apex:.2f} s", "numeric": round(t_apex, 4)},
            ],
            "summary": f"Constant vx = {vx:.2f} m/s across {t_flight:.2f} s flight.",
        }

    if slug == "simple-harmonic-oscillator":
        m, k, amp, c = params["mass"], params["stiffness"], params["amplitude"], params["damping"]
        omega0 = math.sqrt(k / m)
        period = (2.0 * math.pi) / omega0
        freq = omega0 / (2.0 * math.pi)
        energy = 0.5 * k * (amp**2)
        zeta = c / (2.0 * math.sqrt(k * m))
        regime = (
            "underdamped"
            if zeta < 1.0
            else ("critical" if math.isclose(zeta, 1.0, abs_tol=1e-2) else "overdamped")
        )
        return {
            "params": params,
            "outputs": [
                {
                    "label": "Angular Frequency w0",
                    "value": f"{omega0:.3f} rad/s",
                    "numeric": round(omega0, 4),
                },
                {"label": "Period T", "value": f"{period:.3f} s", "numeric": round(period, 4)},
                {"label": "Frequency f", "value": f"{freq:.3f} Hz", "numeric": round(freq, 4)},
                {
                    "label": "Total Energy E0",
                    "value": f"{energy:.2f} J",
                    "numeric": round(energy, 4),
                },
                {
                    "label": "Damping Ratio zeta",
                    "value": f"{zeta:.3f} ({regime})",
                    "numeric": round(zeta, 4),
                },
            ],
            "summary": f"omega_0 = {omega0:.2f} rad/s; regime is {regime}.",
        }

    if slug == "electric-circuit-rc":
        vs, r, c_farad, t = (
            params["voltage"],
            params["resistance"],
            params["capacitance"] / 1000.0,
            params["elapsedTime"],
        )
        tau = r * c_farad
        i_peak = vs / r
        vc_t = vs * (1.0 - math.exp(-t / tau))
        i_t = i_peak * math.exp(-t / tau)
        p_t = (i_t**2) * r
        return {
            "params": params,
            "outputs": [
                {
                    "label": "Peak Current I0",
                    "value": f"{i_peak * 1000:.2f} mA",
                    "numeric": round(i_peak, 6),
                },
                {"label": "Time Constant tau", "value": f"{tau:.3f} s", "numeric": round(tau, 4)},
                {
                    "label": "Capacitor Voltage Vc(t)",
                    "value": f"{vc_t:.2f} V",
                    "numeric": round(vc_t, 4),
                },
                {
                    "label": "Instant Current I(t)",
                    "value": f"{i_t * 1000:.2f} mA",
                    "numeric": round(i_t, 6),
                },
                {"label": "Resistor Power P(t)", "value": f"{p_t:.4f} W", "numeric": round(p_t, 4)},
            ],
            "summary": (
                f"Capacitor reaches {(vc_t / vs * 100):.1f}% of {vs:.1f} V at t = {t:.2f} s."
            ),
        }

    if slug == "solar-system-orrery":
        mars_t, jupiter_t = 1.524**1.5, 5.204**1.5
        return {
            "params": params,
            "outputs": [
                {"label": "Earth Period", "value": "1.00 yr", "numeric": 1.0},
                {
                    "label": "Mars Period (1.52 AU)",
                    "value": f"{mars_t:.2f} yr",
                    "numeric": round(mars_t, 3),
                },
                {
                    "label": "Jupiter Period (5.20 AU)",
                    "value": f"{jupiter_t:.2f} yr",
                    "numeric": round(jupiter_t, 3),
                },
                {
                    "label": "Simulation Rate",
                    "value": f"{params['yearsPerSec']:.1f} yr/s",
                    "numeric": params["yearsPerSec"],
                },
            ],
            "summary": "Kepler's T^2 = a^3 yields exact orbital year ratios across planets.",
        }

    if slug == "lunar-phases-eclipse":
        phi = math.radians(params["phaseAngle"])
        illum = ((1.0 - math.cos(phi)) / 2.0) * 100.0
        tilt = params["nodeTilt"]
        mod_angle = params["phaseAngle"] % 360.0
        phase_name = (
            "New Moon"
            if mod_angle < 20 or mod_angle > 340
            else "Waxing Crescent"
            if mod_angle < 80
            else "First Quarter"
            if mod_angle <= 100
            else "Waxing Gibbous"
            if mod_angle < 170
            else "Full Moon"
            if mod_angle <= 190
            else "Waning Gibbous"
            if mod_angle < 260
            else "Third Quarter"
            if mod_angle <= 280
            else "Waning Crescent"
        )
        eclipse_ok = tilt <= 1.5 and (
            abs(mod_angle - 180.0) < 12 or mod_angle < 12 or mod_angle > 348
        )
        return {
            "params": params,
            "outputs": [
                {"label": "Lunar Phase", "value": phase_name, "numeric": round(mod_angle, 1)},
                {
                    "label": "Illuminated Fraction",
                    "value": f"{illum:.1f}%",
                    "numeric": round(illum, 2),
                },
                {"label": "Nodal Tilt", "value": f"{tilt:.1f} deg", "numeric": tilt},
                {
                    "label": "Eclipse Window",
                    "value": "Aligned" if eclipse_ok else "Shadow Misses",
                    "numeric": 1.0 if eclipse_ok else 0.0,
                },
            ],
            "summary": f"{phase_name} ({illum:.1f}% lit); eclipse needs node tilt <= 1.5 deg.",
        }

    if slug == "molecular-geometry-explorer":
        preset = int(round(params["geometryPreset"]))
        catalog = {
            1: (
                "CH4 (Methane)",
                "Tetrahedral",
                "sp3",
                109.47,
                109.0 * params["bondScale"],
                "Nonpolar",
            ),
            2: (
                "NH3 (Ammonia)",
                "Trigonal Pyramidal",
                "sp3",
                107.0,
                101.7 * params["bondScale"],
                "Polar",
            ),
            3: (
                "BF3 (Boron Trifluoride)",
                "Trigonal Planar",
                "sp2",
                120.0,
                131.0 * params["bondScale"],
                "Nonpolar",
            ),
            4: (
                "CO2 (Carbon Dioxide)",
                "Linear",
                "sp",
                180.0,
                116.0 * params["bondScale"],
                "Nonpolar",
            ),
        }
        name, geom, hyb, angle, bond_pm, pol = catalog.get(preset, catalog[1])
        return {
            "params": params,
            "outputs": [
                {"label": "Molecule", "value": name, "numeric": float(preset)},
                {"label": "VSEPR Geometry", "value": geom, "numeric": angle},
                {"label": "Hybridization", "value": hyb, "numeric": 0.0},
                {"label": "Bond Angle", "value": f"{angle:.2f} deg", "numeric": angle},
                {
                    "label": "Scaled Bond Length",
                    "value": f"{bond_pm:.1f} pm",
                    "numeric": round(bond_pm, 2),
                },
                {"label": "Net Polarity", "value": pol, "numeric": 0.0},
            ],
            "summary": f"{name} minimizes electron repulsion into {geom} ({angle:.2f} deg).",
        }

    if slug == "bohr-atomic-orbitals":
        z = int(round(params["atomicNumber"]))
        names = {
            1: "H",
            2: "He",
            3: "Li",
            4: "Be",
            5: "B",
            6: "C",
            7: "N",
            8: "O",
            9: "F",
            10: "Ne",
        }
        n1_count, n2_count = min(2, z), max(0, z - 2)
        highest_n = 1 if z <= 2 else 2
        e_val = -13.6 * (z**2) / (highest_n**2)
        r_scaled = (highest_n**2) / z
        return {
            "params": params,
            "outputs": [
                {"label": "Element", "value": f"{names.get(z, z)} (Z={z})", "numeric": float(z)},
                {
                    "label": "Shell Configuration",
                    "value": f"n1:{n1_count}, n2:{n2_count}",
                    "numeric": float(highest_n),
                },
                {
                    "label": "Hydrogenic Valence E_n",
                    "value": f"{e_val:.1f} eV",
                    "numeric": round(e_val, 2),
                },
                {
                    "label": "Valence Bohr Ratio",
                    "value": f"{r_scaled:.3f}",
                    "numeric": round(r_scaled, 4),
                },
            ],
            "summary": f"Z={z} places {n1_count} electron(s) in n=1 and {n2_count} in n=2.",
        }

    if slug == "harmonic-wave-surface":
        k, amp, sep = params["frequency"], params["amplitude"], params["sourceSeparation"]
        wavelength = (2.0 * math.pi) / k
        peak = amp * (2.0 if sep > 0 else 1.0)
        return {
            "params": params,
            "outputs": [
                {
                    "label": "Wavelength lambda",
                    "value": f"{wavelength:.3f} m",
                    "numeric": round(wavelength, 4),
                },
                {
                    "label": "Max Superposition Peak",
                    "value": f"{peak:.2f} m",
                    "numeric": round(peak, 4),
                },
                {
                    "label": "Source Mode",
                    "value": "Dual Coherent" if sep > 0 else "Single Radial",
                    "numeric": sep,
                },
            ],
            "summary": f"Wavenumber k={k:.2f} rad/m sets wavelength lambda={wavelength:.2f} m.",
        }

    if slug == "derivative-tangent-explorer":
        x_sym, y_sym = sp.symbols("x y")
        a_sym = sp.Rational(params["alpha"]).limit_denominator(100)
        b_sym = sp.Rational(params["beta"]).limit_denominator(100)
        expr = a_sym * x_sym**2 + b_sym * y_sym**2
        df_dx = sp.diff(expr, x_sym)
        df_dy = sp.diff(expr, y_sym)
        x0, y0, h = params["x0"], 0.4, params["stepH"]
        f_val = float(expr.subs({x_sym: x0, y_sym: y0}))
        f_next = float(expr.subs({x_sym: x0 + h, y_sym: y0}))
        exact_slope = float(df_dx.subs({x_sym: x0, y_sym: y0}))
        exact_dy = float(df_dy.subs({x_sym: x0, y_sym: y0}))
        secant_slope = (f_next - f_val) / h
        abs_err = abs(secant_slope - exact_slope)
        return {
            "params": params,
            "outputs": [
                {
                    "label": "Symbolic df/dx (SymPy)",
                    "value": str(df_dx),
                    "numeric": round(exact_slope, 4),
                },
                {
                    "label": "Exact Tangent Slope @x0",
                    "value": f"{exact_slope:.4f}",
                    "numeric": round(exact_slope, 4),
                },
                {
                    "label": "Secant Slope (x0 -> x0+h)",
                    "value": f"{secant_slope:.4f}",
                    "numeric": round(secant_slope, 4),
                },
                {
                    "label": "Secant Approximation Error",
                    "value": f"{abs_err:.4f}",
                    "numeric": round(abs_err, 4),
                },
                {
                    "label": "Gradient (df/dx, df/dy)",
                    "value": f"({exact_slope:.2f}, {exact_dy:.2f})",
                    "numeric": math.hypot(exact_slope, exact_dy),
                },
            ],
            "summary": (
                f"SymPy exact derivative {df_dx} = {exact_slope:.3f}; error = {abs_err:.3f}."
            ),
        }

    if slug == "matrix-linear-transform":
        sx, sy, sh, yaw = (
            params["scaleX"],
            params["scaleY"],
            params["shearXY"],
            math.radians(params["yawDeg"]),
        )
        c, s = math.cos(yaw), math.sin(yaw)
        m00, m01 = c * sx, c * sh - s * sy
        m10, m11 = s * sx, s * sh + c * sy
        mat = sp.Matrix(
            [[round(m00, 6), round(m01, 6), 0], [round(m10, 6), round(m11, 6), 0], [0, 0, 1]]
        )
        det = float(mat.det())
        tr = float(mat.trace())
        return {
            "params": params,
            "outputs": [
                {"label": "Determinant det(A)", "value": f"{det:.3f}", "numeric": round(det, 4)},
                {"label": "Trace tr(A)", "value": f"{tr:.3f}", "numeric": round(tr, 4)},
                {
                    "label": "Invertibility",
                    "value": "Singular" if abs(det) < 1e-4 else "Invertible",
                    "numeric": abs(det),
                },
                {
                    "label": "Transformed i'",
                    "value": f"({m00:.2f}, {m10:.2f}, 0)",
                    "numeric": math.hypot(m00, m10),
                },
                {
                    "label": "Transformed j'",
                    "value": f"({m01:.2f}, {m11:.2f}, 0)",
                    "numeric": math.hypot(m01, m11),
                },
            ],
            "summary": f"Volume scales by |det(A)| = {abs(det):.2f}; shear preserves determinant.",
        }

    if slug == "dna-double-helix":
        bp, twist = int(round(params["basePairs"])), params["twistDeg"]
        length_nm = (bp - 1) * 0.34
        turns = (bp * twist) / 360.0
        return {
            "params": params,
            "outputs": [
                {
                    "label": "Axial Length",
                    "value": f"{length_nm:.2f} nm",
                    "numeric": round(length_nm, 3),
                },
                {
                    "label": "Helical Turns",
                    "value": f"{turns:.2f} turns",
                    "numeric": round(turns, 3),
                },
                {
                    "label": "Base Pairs / Turn",
                    "value": f"{360.0 / twist:.2f} bp/turn",
                    "numeric": round(360.0 / twist, 2),
                },
            ],
            "summary": f"{bp} stacked base pairs span {length_nm:.2f} nm across {turns:.2f} turns.",
        }

    if slug == "neuron-action-potential":
        stim, myelin = params["stimulusMv"], params["myelination"]
        membrane_v = -70.0 + stim
        fires = membrane_v >= -55.0
        peak_v = 30.0 if fires else membrane_v
        speed_ms = (15.0 * myelin) if fires else 0.0
        return {
            "params": params,
            "outputs": [
                {
                    "label": "Initial Depolarization",
                    "value": f"{membrane_v:.1f} mV",
                    "numeric": round(membrane_v, 2),
                },
                {
                    "label": "Threshold Status (-55 mV)",
                    "value": "FIRES Spike" if fires else "Sub-threshold",
                    "numeric": 1.0 if fires else 0.0,
                },
                {"label": "Peak Membrane Voltage", "value": f"{peak_v:+.1f} mV", "numeric": peak_v},
                {
                    "label": "Conduction Velocity",
                    "value": f"{speed_ms:.1f} m/s",
                    "numeric": round(speed_ms, 2),
                },
            ],
            "summary": "Crossing -55 mV triggers a +30 mV all-or-none propagating spike.",
        }

    if slug == "binary-search-tree-3d":
        target = int(round(params["targetKey"]))
        tree: dict[int, tuple[int | None, int | None]] = {
            50: (30, 70),
            30: (20, 40),
            70: (60, 80),
            20: (10, None),
            40: (None, None),
            60: (55, 65),
            80: (None, 90),
            10: (None, None),
            55: (None, None),
            65: (None, None),
            90: (None, None),
        }
        path: list[int] = []
        cur: int | None = 50
        found = False
        while cur is not None:
            path.append(cur)
            if cur == target:
                found = True
                break
            left, right = tree[cur]
            cur = left if target < cur else right
        return {
            "params": params,
            "outputs": [
                {"label": "Nodes Count", "value": "11", "numeric": 11.0},
                {
                    "label": "Comparisons Taken",
                    "value": str(len(path)),
                    "numeric": float(len(path)),
                },
                {
                    "label": "Visited Path",
                    "value": " -> ".join(map(str, path)),
                    "numeric": float(len(path)),
                },
                {
                    "label": "Lookup Result",
                    "value": f"Found {target}" if found else "Not Found",
                    "numeric": 1.0 if found else 0.0,
                },
            ],
            "summary": f"Visited {' -> '.join(map(str, path))} ({len(path)} step(s)).",
        }

    x1, x2, w1, w2, b = params["x1"], params["x2"], params["w1"], params["w2"], params["bias"]
    z = w1 * x1 + w2 * x2 + b
    sigmoid = 1.0 / (1.0 + math.exp(-max(-30.0, min(30.0, z))))
    relu = max(0.0, z)
    return {
        "params": params,
        "outputs": [
            {"label": "Pre-Activation z", "value": f"{z:.3f}", "numeric": round(z, 4)},
            {
                "label": "Sigmoid Output sigma(z)",
                "value": f"{sigmoid * 100:.1f}%",
                "numeric": round(sigmoid, 4),
            },
            {"label": "ReLU Activation", "value": f"{relu:.3f}", "numeric": round(relu, 4)},
            {
                "label": "Predicted Class",
                "value": "Positive (1)" if sigmoid >= 0.5 else "Negative (0)",
                "numeric": 1.0 if sigmoid >= 0.5 else 0.0,
            },
        ],
        "summary": f"Weighted sum z = {z:.2f} yields {sigmoid * 100:.1f}% confidence.",
    }
