export type LabSceneSlug =
  | 'orbital-kepler-sandbox'
  | 'projectile-motion-lab'
  | 'simple-harmonic-oscillator'
  | 'electric-circuit-rc'
  | 'solar-system-orrery'
  | 'lunar-phases-eclipse'
  | 'molecular-geometry-explorer'
  | 'bohr-atomic-orbitals'
  | 'harmonic-wave-surface'
  | 'derivative-tangent-explorer'
  | 'matrix-linear-transform'
  | 'dna-double-helix'
  | 'neuron-action-potential'
  | 'binary-search-tree-3d'
  | 'neural-network-forward'

export type LabDomain =
  | 'physics'
  | 'astronomy'
  | 'chemistry'
  | 'mathematics'
  | 'biology'
  | 'computer-science'

export interface SimParamDefinition {
  key: string
  label: string
  unit: string
  min: number
  max: number
  default: number
  step: number
  description: string
}

export interface SimulationCatalogEntry {
  slug: LabSceneSlug
  title: string
  domain: LabDomain
  description: string
  equations: string[]
  assumptions: string[]
  simplifications: string[]
  learning_objectives: string[]
  related_questions: string[]
  legend: Array<{ color: string; label: string }>
  parameters: SimParamDefinition[]
  default_state: Record<string, number>
}

export interface SimulationMetricOutput {
  label: string
  value: string
  numeric: number
}

export interface SimulationComputation {
  outputs: SimulationMetricOutput[]
  summary: string
}

export const LAB_SIMULATION_CATALOG: SimulationCatalogEntry[] = [
  {
    slug: 'orbital-kepler-sandbox',
    title: 'Keplerian Orbital Dynamics',
    domain: 'physics',
    description:
      'Inspect gravitational central-force ellipses, orbital plane inclination, and vis-viva speed conservation.',
    equations: [
      'T = 2\\pi \\sqrt{\\frac{a^3}{GM}}',
      'v = \\sqrt{GM\\left(\\frac{2}{r} - \\frac{1}{a}\\right)}',
      '\\mathbf{L} = \\mathbf{r} \\times \\mathbf{p} = \\text{const}',
    ],
    assumptions: [
      'Two-body central gravitational potential with central mass M >> m_planet.',
      'Negligible third-body perturbations and relativistic precession.',
    ],
    simplifications: [
      'Astronomical distances and periods are scaled for interactive 3D viewport inspection.',
    ],
    learning_objectives: [
      'Connect semi-major axis a and stellar mass M to period T.',
      'Observe speed peaking at periapsis and dropping at apoapsis.',
    ],
    related_questions: [
      'Why does doubling stellar mass reduce orbital period by sqrt(2)?',
      'How does conservation of angular momentum explain Kepler’s Second Law?',
    ],
    legend: [
      { color: '#f59e0b', label: 'Central Star (Gravity Focus)' },
      { color: '#0284c7', label: 'Inner Elliptical Orbiter' },
      { color: '#4f46e5', label: 'Inclined Outer Body' },
    ],
    parameters: [
      { key: 'speed', label: 'Time Scale', unit: '×', min: 0.2, max: 3.0, default: 1.0, step: 0.1, description: 'Playback speed multiplier.' },
      { key: 'inclination', label: 'Outer Inclination', unit: '°', min: 0, max: 45, default: 14, step: 1, description: 'Inclination angle relative to ecliptic.' },
      { key: 'stellarMass', label: 'Stellar Mass', unit: 'M☉', min: 0.5, max: 3.0, default: 1.0, step: 0.1, description: 'Central mass multiplier.' },
      { key: 'eccentricity', label: 'Inner Eccentricity', unit: '', min: 0, max: 0.6, default: 0.28, step: 0.02, description: 'Inner orbit flattening.' },
    ],
    default_state: { speed: 1.0, inclination: 14, stellarMass: 1.0, eccentricity: 0.28 },
  },
  {
    slug: 'projectile-motion-lab',
    title: 'Projectile Motion Kinematics',
    domain: 'physics',
    description:
      'Analyze parabolic trajectories, horizontal range, apex height, and flight time under uniform gravity.',
    equations: [
      'x(t) = v_0 \\cos(\\theta)\\,t',
      'y(t) = y_0 + v_0 \\sin(\\theta)\\,t - \\frac{1}{2}g t^2',
      'H_{\\max} = y_0 + \\frac{(v_0 \\sin\\theta)^2}{2g}',
    ],
    assumptions: ['Uniform downward gravitational field g with zero aerodynamic drag.'],
    simplifications: ['Wind resistance and Magnus spin effects are neglected.'],
    learning_objectives: [
      'Observe constant horizontal velocity vs. uniformly accelerated vertical motion.',
      'Compare Earth (9.81 m/s²) vs. Lunar (1.62 m/s²) trajectories.',
    ],
    related_questions: [
      'Why does launching from a height > 0 shift optimal range angle below 45°?',
    ],
    legend: [
      { color: '#2563eb', label: 'Parabolic Trajectory Curve' },
      { color: '#22d3ee', label: 'Moving Projectile Sphere' },
      { color: '#f59e0b', label: 'Peak Apex Height Marker' },
    ],
    parameters: [
      { key: 'velocity', label: 'Launch Speed v₀', unit: 'm/s', min: 5, max: 35, default: 18, step: 0.5, description: 'Initial launch magnitude.' },
      { key: 'angle', label: 'Launch Angle θ', unit: '°', min: 10, max: 85, default: 45, step: 1, description: 'Angle above horizon.' },
      { key: 'gravity', label: 'Gravity g', unit: 'm/s²', min: 1.6, max: 20, default: 9.81, step: 0.2, description: 'Gravitational acceleration.' },
      { key: 'height', label: 'Initial Height y₀', unit: 'm', min: 0, max: 10, default: 1.0, step: 0.5, description: 'Elevation above ground plane.' },
    ],
    default_state: { velocity: 18, angle: 45, gravity: 9.81, height: 1.0 },
  },
  {
    slug: 'simple-harmonic-oscillator',
    title: 'Simple Harmonic Spring-Mass Oscillator',
    domain: 'physics',
    description:
      'Explore Hooke restoring force, angular frequency ω₀, viscous damping ratio ζ, and mechanical energy.',
    equations: [
      'm\\ddot{x} + c\\dot{x} + kx = 0',
      '\\omega_0 = \\sqrt{\\frac{k}{m}}, \\quad T = \\frac{2\\pi}{\\omega_0}',
      'E_0 = \\frac{1}{2}kA^2',
    ],
    assumptions: ['Linear Hookean spring F = -kx and viscous velocity damping -cv.'],
    simplifications: ['Helical spring self-mass and coil surge waves omitted.'],
    learning_objectives: ['Relate mass and stiffness to natural frequency and oscillation period.'],
    related_questions: ['Why does doubling mass increase oscillation period by sqrt(2)?'],
    legend: [
      { color: '#0891b2', label: 'Oscillating Mass Block' },
      { color: '#94a3b8', label: 'Helical Spring Coils' },
      { color: '#22c55e', label: 'Equilibrium Origin Plane' },
    ],
    parameters: [
      { key: 'mass', label: 'Mass m', unit: 'kg', min: 0.5, max: 10, default: 2.0, step: 0.25, description: 'Inertial block mass.' },
      { key: 'stiffness', label: 'Spring Constant k', unit: 'N/m', min: 2, max: 50, default: 18, step: 1, description: 'Spring stiffness.' },
      { key: 'amplitude', label: 'Amplitude A', unit: 'm', min: 0.3, max: 2.0, default: 1.2, step: 0.1, description: 'Initial displacement.' },
      { key: 'damping', label: 'Damping c', unit: 'kg/s', min: 0, max: 2.5, default: 0.15, step: 0.05, description: 'Viscous damping.' },
    ],
    default_state: { mass: 2.0, stiffness: 18, amplitude: 1.2, damping: 0.15 },
  },
  {
    slug: 'electric-circuit-rc',
    title: 'Deterministic RC Electric Circuit',
    domain: 'physics',
    description:
      'Simulate Ohm’s Law current flow, RC time constant τ = RC, capacitor charging, and power dissipation.',
    equations: [
      'I_0 = \\frac{V_s}{R}, \\quad \\tau = RC',
      'V_C(t) = V_s\\left(1 - e^{-t/\\tau}\\right)',
    ],
    assumptions: ['Ideal DC source with lumped resistor R and ideal capacitor C.'],
    simplifications: ['Wire inductance and dielectric leakage current are neglected.'],
    learning_objectives: ['Verify exponential capacitor charging and current decay after switching on.'],
    related_questions: ['Why does capacitor voltage reach 63.2% of supply at t = tau?'],
    legend: [
      { color: '#ef4444', label: 'DC Battery Source Vs' },
      { color: '#f59e0b', label: 'Resistor R (Ohm’s Law)' },
      { color: '#38bdf8', label: 'Capacitor C Charge Level' },
    ],
    parameters: [
      { key: 'voltage', label: 'Supply Voltage Vs', unit: 'V', min: 1, max: 24, default: 12, step: 0.5, description: 'DC battery EMF.' },
      { key: 'resistance', label: 'Resistance R', unit: 'Ω', min: 10, max: 1000, default: 120, step: 10, description: 'Series resistor value.' },
      { key: 'capacitance', label: 'Capacitance C', unit: 'mF', min: 0.5, max: 20, default: 4.0, step: 0.5, description: 'Capacitance in mF.' },
      { key: 'elapsedTime', label: 'Elapsed Time t', unit: 's', min: 0, max: 5, default: 0.5, step: 0.05, description: 'Switch-on evaluation time.' },
    ],
    default_state: { voltage: 12, resistance: 120, capacitance: 4.0, elapsedTime: 0.5 },
  },
  {
    slug: 'solar-system-orrery',
    title: 'Inner & Outer Solar System Orrery',
    domain: 'astronomy',
    description:
      'Compare scaled heliocentric periods of Mercury, Venus, Earth, Mars, and Jupiter using T = a^(3/2).',
    equations: ['T_{\\text{yr}} = a_{\\text{AU}}^{3/2}', 'v \\propto a^{-1/2}'],
    assumptions: ['Coplanar near-circular heliocentric orbits at mean semi-major axes.'],
    simplifications: ['Planetary radii and outer orbit distances are visually compressed.'],
    learning_objectives: ['Observe why inner planets lap outer gas giants via Kepler’s Third Law.'],
    related_questions: ['How long is one Jovian year at 5.20 AU compared to Earth?'],
    legend: [
      { color: '#fbbf24', label: 'Sun (Central Focus)' },
      { color: '#38bdf8', label: 'Earth (1.00 AU)' },
      { color: '#f97316', label: 'Jupiter (5.20 AU)' },
    ],
    parameters: [
      { key: 'yearsPerSec', label: 'Simulation Rate', unit: 'yr/s', min: 0.1, max: 2.5, default: 0.4, step: 0.1, description: 'Earth years per second.' },
      { key: 'axialTilt', label: 'Ecliptic Tilt', unit: '°', min: 0, max: 45, default: 15, step: 1, description: 'Orbital plane visual tilt.' },
    ],
    default_state: { yearsPerSec: 0.4, axialTilt: 15 },
  },
  {
    slug: 'lunar-phases-eclipse',
    title: 'Moon Phases & Eclipse Geometry',
    domain: 'astronomy',
    description:
      'Inspect illuminated lunar phase fraction vs. phase angle and nodal tilt requirements for eclipses.',
    equations: ['f_{\\text{illum}}(\\phi) = \\frac{1 - \\cos(\\phi)}{2}'],
    assumptions: ['Parallel sunlight illuminating the Earth-Moon system along +X.'],
    simplifications: ['Earth-Moon separation distance is compressed for clear shadow geometry.'],
    learning_objectives: ['Distinguish phase viewing geometry from rare syzygy eclipse alignment.'],
    related_questions: ['Why doesn’t a lunar eclipse happen during every Full Moon?'],
    legend: [
      { color: '#38bdf8', label: 'Earth' },
      { color: '#cbd5e1', label: 'Moon (Orbital Phase)' },
      { color: '#fbbf24', label: 'Solar Light Rays' },
    ],
    parameters: [
      { key: 'phaseAngle', label: 'Phase Angle φ', unit: '°', min: 0, max: 360, default: 110, step: 5, description: '0° New, 180° Full.' },
      { key: 'nodeTilt', label: 'Orbital Tilt', unit: '°', min: 0, max: 15, default: 5.1, step: 0.3, description: 'Inclination vs ecliptic (actual 5.14°).' },
    ],
    default_state: { phaseAngle: 110, nodeTilt: 5.1 },
  },
  {
    slug: 'molecular-geometry-explorer',
    title: '3D Molecular Geometry Explorer (VSEPR)',
    domain: 'chemistry',
    description:
      'Switch between tetrahedral CH4 (109.5°), pyramidal NH3 (107°), trigonal planar BF3 (120°), and linear CO2 (180°).',
    equations: ['\\theta_{\\text{tetra}} = \\arccos(-1/3) \\approx 109.47^\\circ'],
    assumptions: ['Idealized gas-phase equilibrium VSEPR valence shell geometries.'],
    simplifications: ['Nuclei and valence pairs shown as ball-and-stick centers.'],
    learning_objectives: ['Compare sp3, sp2, and sp hybrid bond angles and lone-pair compression.'],
    related_questions: ['Why is CO2 symmetric and nonpolar while NH3 carries a dipole moment?'],
    legend: [
      { color: '#334155', label: 'Central Atom' },
      { color: '#e2e8f0', label: 'Bonded Ligands' },
      { color: '#a855f7', label: 'Lone Electron Pair (NH3)' },
    ],
    parameters: [
      { key: 'rotationSpeed', label: 'Rotation Speed', unit: 'rad/s', min: 0, max: 2.0, default: 0.4, step: 0.05, description: 'Continuous rotation speed.' },
      { key: 'bondScale', label: 'Bond Scale', unit: '×', min: 0.7, max: 1.4, default: 1.0, step: 0.05, description: 'Bond length scale factor.' },
      { key: 'geometryPreset', label: 'Molecule (1=CH4,2=NH3,3=BF3,4=CO2)', unit: '', min: 1, max: 4, default: 1, step: 1, description: '1=CH4, 2=NH3, 3=BF3, 4=CO2.' },
    ],
    default_state: { rotationSpeed: 0.4, bondScale: 1.0, geometryPreset: 1 },
  },
  {
    slug: 'bohr-atomic-orbitals',
    title: 'Quantized Atomic Shells & Energy Levels',
    domain: 'chemistry',
    description:
      'Vary atomic number Z (1=Hydrogen to 10=Neon) to inspect quantized n=1, n=2 shells and binding energies.',
    equations: ['E_n = -\\frac{13.6\\,Z^2}{n^2}\\ \\text{eV}', 'N_{\\max}(n) = 2n^2'],
    assumptions: ['Hydrogenic principal shell energy and radial Z-contraction scaling.'],
    simplifications: ['Subshell angular lobes (s/p) represented by concentric orbital rings.'],
    learning_objectives: ['See higher nuclear charge Z pull electrons inward and lower valence energy.'],
    related_questions: ['How many electrons fill the n=1 and n=2 shells completely?'],
    legend: [
      { color: '#ef4444', label: 'Nucleus (Z Protons)' },
      { color: '#38bdf8', label: 'Bound Electrons' },
      { color: '#64748b', label: 'Quantized Shell Rings' },
    ],
    parameters: [
      { key: 'atomicNumber', label: 'Atomic Number Z', unit: 'p⁺', min: 1, max: 10, default: 6, step: 1, description: 'Z from 1 (H) to 10 (Ne).' },
      { key: 'orbitRate', label: 'Orbit Speed', unit: '×', min: 0, max: 2.5, default: 1.0, step: 0.1, description: 'Orbital animation rate.' },
    ],
    default_state: { atomicNumber: 6, orbitRate: 1.0 },
  },
  {
    slug: 'harmonic-wave-surface',
    title: 'Standing Wave & Dual-Source Interference',
    domain: 'mathematics',
    description:
      'Real-time 3D scalar wave surface z(x,y,t) demonstrating constructive and destructive interference.',
    equations: [
      'z(x,y,t) = A e^{-\\gamma r_1}\\sin(kr_1 - \\omega t) + A e^{-\\gamma r_2}\\sin(kr_2 - \\omega t)',
      '\\lambda = \\frac{2\\pi}{k}',
    ],
    assumptions: ['Linear wave superposition in an isotropic 2D medium.'],
    simplifications: ['Perimeter reflection waves are neglected.'],
    learning_objectives: ['Relate wavenumber k to wavelength λ and observe nodal interference fringes.'],
    related_questions: ['Where do destructive nodal curves appear between two coherent point sources?'],
    legend: [
      { color: '#2563eb', label: 'Wave Surface z(x,y,t)' },
      { color: '#22d3ee', label: 'Primary Wave Source' },
      { color: '#a855f7', label: 'Secondary Coherent Source' },
    ],
    parameters: [
      { key: 'frequency', label: 'Wavenumber k', unit: 'rad/m', min: 0.5, max: 4.0, default: 1.6, step: 0.1, description: 'Spatial frequency k.' },
      { key: 'amplitude', label: 'Amplitude A', unit: 'm', min: 0.2, max: 1.4, default: 0.75, step: 0.05, description: 'Peak displacement.' },
      { key: 'sourceSeparation', label: 'Source Separation', unit: 'm', min: 0, max: 3.0, default: 1.6, step: 0.2, description: '0=single source, >0=two coherent sources.' },
    ],
    default_state: { frequency: 1.6, amplitude: 0.75, sourceSeparation: 1.6 },
  },
  {
    slug: 'derivative-tangent-explorer',
    title: 'Derivatives, Secants & Tangent Plane (SymPy)',
    domain: 'mathematics',
    description:
      'Manipulate curvature (α, β), point x₀, and step h on z = αx² + βy² to inspect exact tangent vs. secant slope.',
    equations: [
      'f(x,y) = \\alpha x^2 + \\beta y^2',
      '\\nabla f = (2\\alpha x,\\; 2\\beta y)',
    ],
    assumptions: ['Smooth polynomial manifold evaluated over [-2.4, 2.4]².'],
    simplifications: ['Mesh domain is bounded visually to keep saddle curvature centered.'],
    learning_objectives: ['Watch secant slope converge to ∂f/∂x as step size h → 0.'],
    related_questions: ['How does opposing signs of α and β create a hyperbolic saddle point?'],
    legend: [
      { color: '#38bdf8', label: 'Surface f(x, y)' },
      { color: '#f59e0b', label: 'Exact Tangent Plane at x₀' },
      { color: '#22c55e', label: 'Secant Neighbor (x₀ + h)' },
    ],
    parameters: [
      { key: 'alpha', label: 'X Curvature α', unit: '', min: -0.8, max: 0.8, default: 0.4, step: 0.1, description: 'x² curvature.' },
      { key: 'beta', label: 'Y Curvature β', unit: '', min: -0.8, max: 0.8, default: -0.3, step: 0.1, description: 'y² curvature (negative = saddle).' },
      { key: 'x0', label: 'Evaluation x₀', unit: '', min: -1.5, max: 1.5, default: 0.8, step: 0.1, description: 'Tangent contact point.' },
      { key: 'stepH', label: 'Secant Step h', unit: '', min: 0.05, max: 1.2, default: 0.6, step: 0.05, description: 'Finite difference step h.' },
    ],
    default_state: { alpha: 0.4, beta: -0.3, x0: 0.8, stepH: 0.6 },
  },
  {
    slug: 'matrix-linear-transform',
    title: '3D Linear Matrix Transformations',
    domain: 'mathematics',
    description:
      'Deform the unit cube and basis vectors (î, ĵ, k̂) with scaling, shear, and rotation to visualize det(A).',
    equations: ["\\mathbf{v}' = A\\mathbf{v}, \\quad V' = |\\det(A)|\\,V"],
    assumptions: ['Linear map T(v) = A v fixing the coordinate origin (0,0,0).'],
    simplifications: ['Parameterized across primary 2D-plane scale, XY shear, and Z rotation.'],
    learning_objectives: ['Verify that matrix columns equal transformed basis vectors and |det(A)| measures volume scaling.'],
    related_questions: ['What happens geometrically to the unit cube when Scale X = 0?'],
    legend: [
      { color: '#ef4444', label: "Transformed i' basis vector" },
      { color: '#22c55e', label: "Transformed j' basis vector" },
      { color: '#38bdf8', label: 'Transformed Parallelepiped' },
    ],
    parameters: [
      { key: 'scaleX', label: 'X Scale (sx)', unit: '', min: 0, max: 2.2, default: 1.4, step: 0.1, description: '0 yields singular collapse.' },
      { key: 'scaleY', label: 'Y Scale (sy)', unit: '', min: 0.2, max: 2.2, default: 1.0, step: 0.1, description: 'Y axis scaling.' },
      { key: 'shearXY', label: 'XY Shear', unit: '', min: -1.2, max: 1.2, default: 0.5, step: 0.1, description: 'Off-diagonal shear.' },
      { key: 'yawDeg', label: 'Rotation Z', unit: '°', min: -90, max: 90, default: 15, step: 5, description: 'Planar rotation.' },
    ],
    default_state: { scaleX: 1.4, scaleY: 1.0, shearXY: 0.5, yawDeg: 15 },
  },
  {
    slug: 'dna-double-helix',
    title: 'B-DNA Double Helix Architecture',
    domain: 'biology',
    description:
      'Inspect antiparallel sugar-phosphate backbones, base-pair twist (34.3°), and Watson–Crick pairing.',
    equations: ['L = (N_{\\text{bp}} - 1) \\times 0.34\\ \\text{nm}', '\\text{Turns} = \\frac{N_{\\text{bp}}\\theta}{360^\\circ}'],
    assumptions: ['Right-handed B-form helical backbone symmetry.'],
    simplifications: ['Base pairs rendered as color-coded hydrogen-bonded rungs rather than all-atom solvent spheres.'],
    learning_objectives: ['Observe pitch, helical turns, and antiparallel strand complementarity.'],
    related_questions: ['How many base pairs make one full 3.4 nm turn in canonical B-DNA?'],
    legend: [
      { color: '#38bdf8', label: "5'→3' Strand Backbone" },
      { color: '#f472b6', label: "3'→5' Complementary Strand" },
      { color: '#22c55e', label: 'Base Pair Rungs (A-T / G-C)' },
    ],
    parameters: [
      { key: 'basePairs', label: 'Base Pairs', unit: 'bp', min: 8, max: 24, default: 14, step: 1, description: 'Base-pair steps rendered.' },
      { key: 'twistDeg', label: 'Twist / Step', unit: '°', min: 20, max: 48, default: 34.3, step: 0.5, description: 'Twist per base pair.' },
      { key: 'rotationSpeed', label: 'Spin Speed', unit: 'rad/s', min: 0, max: 1.5, default: 0.35, step: 0.05, description: 'Helix spin rate.' },
    ],
    default_state: { basePairs: 14, twistDeg: 34.3, rotationSpeed: 0.35 },
  },
  {
    slug: 'neuron-action-potential',
    title: 'Neuron & Synaptic Action Potential',
    domain: 'biology',
    description:
      'Stimulate a myelinated axon above or below the -55 mV firing threshold to observe all-or-none impulse conduction.',
    equations: ['V_{\\text{init}} = -70 + \\Delta V_{\\text{stim}}\\ \\text{mV}', 'v \\propto \\text{Myelination}'],
    assumptions: ['All-or-none spike fires cleanly when depolarization reaches -55 mV.'],
    simplifications: ['Phenomenological propagating spike envelope instead of full 4-ODE Hodgkin-Huxley integration.'],
    learning_objectives: ['Differentiate decaying sub-threshold inputs from propagating +30 mV spikes.'],
    related_questions: ['How do myelin sheaths accelerate action potential propagation along an axon?'],
    legend: [
      { color: '#38bdf8', label: 'Cell Soma & Dendrites' },
      { color: '#fbbf24', label: 'Propagating Action Impulse' },
      { color: '#a855f7', label: 'Axon Synaptic Terminals' },
    ],
    parameters: [
      { key: 'stimulusMv', label: 'Stimulus Depolarization', unit: 'mV', min: 5, max: 35, default: 22, step: 1, description: 'Fires spike when >= 15 mV (-55 mV).' },
      { key: 'myelination', label: 'Myelin Factor', unit: '×', min: 1.0, max: 4.0, default: 2.5, step: 0.25, description: 'Saltatory velocity multiplier.' },
    ],
    default_state: { stimulusMv: 22, myelination: 2.5 },
  },
  {
    slug: 'binary-search-tree-3d',
    title: '3D Binary Search Tree & Search Path',
    domain: 'computer-science',
    description:
      'Trace recursive key comparisons through an 11-node Binary Search Tree and compare comparisons vs. log2(N).',
    equations: ['h_{\\min}(N) = \\lfloor \\log_2 N \\rfloor', 'C_{\\text{lookup}} = O(h)'],
    assumptions: ['Deterministic 11-key tree [10,20,30,40,50,55,60,65,70,80,90] rooted at 50.'],
    simplifications: ['Visualizes search path comparisons without dynamic AVL rotations.'],
    learning_objectives: ['Observe left < root < right partitioning reducing search space at every hop.'],
    related_questions: ['Why does balanced BST lookup scale logarithmically with dataset size?'],
    legend: [
      { color: '#38bdf8', label: 'Unvisited BST Node' },
      { color: '#fbbf24', label: 'Traversed Search Path' },
      { color: '#22c55e', label: 'Located Target Key' },
    ],
    parameters: [
      { key: 'targetKey', label: 'Target Key', unit: '', min: 10, max: 90, default: 65, step: 5, description: 'Search target in tree.' },
      { key: 'spread', label: 'Branch Spread', unit: '×', min: 0.7, max: 1.5, default: 1.0, step: 0.05, description: 'Node horizontal spacing.' },
    ],
    default_state: { targetKey: 65, spread: 1.0 },
  },
  {
    slug: 'neural-network-forward',
    title: '3D Neural Network Forward Pass',
    domain: 'computer-science',
    description:
      'Tune input activations (x1, x2), synaptic weights (w1, w2), and bias b to inspect linear sum z and sigmoid σ(z).',
    equations: ['z = w_1 x_1 + w_2 x_2 + b', '\\sigma(z) = \\frac{1}{1 + e^{-z}}'],
    assumptions: ['Deterministic 2 → 3 → 1 forward pass inference graph.'],
    simplifications: ['Forward evaluation only; backpropagation gradient updates omitted.'],
    learning_objectives: ['See excitatory (green) vs. inhibitory (red) weights shape output confidence σ(z).'],
    related_questions: ['What happens to sigmoid gradient sensitivity when |z| grows very large?'],
    legend: [
      { color: '#22c55e', label: 'Excitatory Weight (w > 0)' },
      { color: '#ef4444', label: 'Inhibitory Weight (w < 0)' },
      { color: '#38bdf8', label: 'Output Neuron Activation σ(z)' },
    ],
    parameters: [
      { key: 'x1', label: 'Input x₁', unit: '', min: -2, max: 2, default: 1.1, step: 0.1, description: 'Feature 1.' },
      { key: 'x2', label: 'Input x₂', unit: '', min: -2, max: 2, default: -0.4, step: 0.1, description: 'Feature 2.' },
      { key: 'w1', label: 'Weight w₁', unit: '', min: -3, max: 3, default: 1.8, step: 0.1, description: 'Synapse weight 1.' },
      { key: 'w2', label: 'Weight w₂', unit: '', min: -3, max: 3, default: -1.2, step: 0.1, description: 'Synapse weight 2.' },
      { key: 'bias', label: 'Bias b', unit: '', min: -2, max: 2, default: 0.2, step: 0.1, description: 'Threshold shift.' },
    ],
    default_state: { x1: 1.1, x2: -0.4, w1: 1.8, w2: -1.2, bias: 0.2 },
  },
]

export const LAB_SIMULATIONS_BY_SLUG = Object.fromEntries(
  LAB_SIMULATION_CATALOG.map((s) => [s.slug, s]),
) as Record<LabSceneSlug, SimulationCatalogEntry>

/**
 * Authoritative local client-side calculation mirroring the backend Python engine
 * so 3D geometry and numerical readouts stay 100% synchronized at 60fps.
 */
export function computeLocalSimulation(
  slug: LabSceneSlug,
  rawParams: Record<string, number>,
): SimulationComputation {
  const defn = LAB_SIMULATIONS_BY_SLUG[slug]
  const p: Record<string, number> = {}
  for (const spec of defn.parameters) {
    const v = Number(rawParams[spec.key] ?? spec.default)
    p[spec.key] = Number.isFinite(v) ? Math.min(spec.max, Math.max(spec.min, v)) : spec.default
  }

  switch (slug) {
    case 'orbital-kepler-sandbox': {
      const m = p.stellarMass
      const e = p.eccentricity
      const tIn = 2 * Math.PI * Math.sqrt(2.5 ** 3 / m)
      const tOut = 2 * Math.PI * Math.sqrt(4.2 ** 3 / m)
      const vPeri = Math.sqrt(m * (2 / (2.5 * (1 - e)) - 1 / 2.5))
      const vApo = Math.sqrt(m * (2 / (2.5 * (1 + e)) - 1 / 2.5))
      return {
        outputs: [
          { label: 'Inner Period T₁', value: `${tIn.toFixed(2)} s_sc`, numeric: tIn },
          { label: 'Outer Period T₂', value: `${tOut.toFixed(2)} s_sc`, numeric: tOut },
          { label: 'Periapsis Speed', value: `${vPeri.toFixed(3)} AU/s`, numeric: vPeri },
          { label: 'Apoapsis Speed', value: `${vApo.toFixed(3)} AU/s`, numeric: vApo },
        ],
        summary: 'Vis-viva speed peaks at closest approach while angular momentum remains conserved.',
      }
    }
    case 'projectile-motion-lab': {
      const th = (p.angle * Math.PI) / 180
      const vx = p.velocity * Math.cos(th)
      const vy0 = p.velocity * Math.sin(th)
      const tFlight = (vy0 + Math.sqrt(vy0 * vy0 + 2 * p.gravity * p.height)) / p.gravity
      const hMax = p.height + (vy0 * vy0) / (2 * p.gravity)
      const range = vx * tFlight
      const impact = Math.hypot(vx, vy0 - p.gravity * tFlight)
      return {
        outputs: [
          { label: 'Flight Time', value: `${tFlight.toFixed(2)} s`, numeric: tFlight },
          { label: 'Peak Height', value: `${hMax.toFixed(2)} m`, numeric: hMax },
          { label: 'Horizontal Range', value: `${range.toFixed(2)} m`, numeric: range },
          { label: 'Impact Speed', value: `${impact.toFixed(2)} m/s`, numeric: impact },
        ],
        summary: `Constant vx = ${vx.toFixed(2)} m/s across ${tFlight.toFixed(2)} s free fall.`,
      }
    }
    case 'simple-harmonic-oscillator': {
      const w0 = Math.sqrt(p.stiffness / p.mass)
      const period = (2 * Math.PI) / w0
      const energy = 0.5 * p.stiffness * p.amplitude * p.amplitude
      const zeta = p.damping / (2 * Math.sqrt(p.stiffness * p.mass))
      return {
        outputs: [
          { label: 'Angular Freq ω₀', value: `${w0.toFixed(3)} rad/s`, numeric: w0 },
          { label: 'Period T', value: `${period.toFixed(3)} s`, numeric: period },
          { label: 'Mechanical Energy E₀', value: `${energy.toFixed(2)} J`, numeric: energy },
          { label: 'Damping Ratio ζ', value: zeta.toFixed(3), numeric: zeta },
        ],
        summary: `Frequency depends solely on sqrt(k/m) = ${w0.toFixed(2)} rad/s.`,
      }
    }
    case 'electric-circuit-rc': {
      const cF = p.capacitance / 1000
      const tau = p.resistance * cF
      const i0 = p.voltage / p.resistance
      const vc = p.voltage * (1 - Math.exp(-p.elapsedTime / tau))
      const iT = i0 * Math.exp(-p.elapsedTime / tau)
      return {
        outputs: [
          { label: 'Peak Current I₀', value: `${(i0 * 1000).toFixed(2)} mA`, numeric: i0 },
          { label: 'Time Constant τ', value: `${tau.toFixed(3)} s`, numeric: tau },
          { label: 'Capacitor Vc(t)', value: `${vc.toFixed(2)} V`, numeric: vc },
          { label: 'Current I(t)', value: `${(iT * 1000).toFixed(2)} mA`, numeric: iT },
        ],
        summary: `Capacitor reaches ${((vc / p.voltage) * 100).toFixed(1)}% of ${p.voltage} V at t = ${p.elapsedTime.toFixed(2)} s.`,
      }
    }
    case 'solar-system-orrery': {
      const marsT = 1.524 ** 1.5
      const jupT = 5.204 ** 1.5
      return {
        outputs: [
          { label: 'Earth Period', value: '1.00 yr', numeric: 1 },
          { label: 'Mars Period', value: `${marsT.toFixed(2)} yr`, numeric: marsT },
          { label: 'Jupiter Period', value: `${jupT.toFixed(2)} yr`, numeric: jupT },
          { label: 'Simulation Rate', value: `${p.yearsPerSec.toFixed(1)} yr/s`, numeric: p.yearsPerSec },
        ],
        summary: 'Outer planets follow Keplerian T = a^(3/2) harmonic periods.',
      }
    }
    case 'lunar-phases-eclipse': {
      const rad = (p.phaseAngle * Math.PI) / 180
      const illum = ((1 - Math.cos(rad)) / 2) * 100
      const mod = p.phaseAngle % 360
      const phase =
        mod < 20 || mod > 340
          ? 'New Moon'
          : mod < 80
            ? 'Waxing Crescent'
            : mod <= 100
              ? 'First Quarter'
              : mod < 170
                ? 'Waxing Gibbous'
                : mod <= 190
                  ? 'Full Moon'
                  : mod < 260
                    ? 'Waning Gibbous'
                    : mod <= 280
                      ? 'Third Quarter'
                      : 'Waning Crescent'
      const aligned = p.nodeTilt <= 1.5 && (Math.abs(mod - 180) < 12 || mod < 12 || mod > 348)
      return {
        outputs: [
          { label: 'Phase', value: phase, numeric: mod },
          { label: 'Illuminated', value: `${illum.toFixed(1)}%`, numeric: illum },
          { label: 'Eclipse Window', value: aligned ? 'Aligned' : 'Shadow Misses', numeric: aligned ? 1 : 0 },
        ],
        summary: `${phase} (${illum.toFixed(1)}% lit); tilt ${p.nodeTilt.toFixed(1)}°.`,
      }
    }
    case 'molecular-geometry-explorer': {
      const idx = Math.round(p.geometryPreset)
      const map: Record<number, [string, string, number, number]> = {
        1: ['CH4', 'Tetrahedral (sp3)', 109.47, 109],
        2: ['NH3', 'Pyramidal (sp3)', 107.0, 101.7],
        3: ['BF3', 'Trigonal Planar (sp2)', 120.0, 131],
        4: ['CO2', 'Linear (sp)', 180.0, 116],
      }
      const [mol, geom, ang, len] = map[idx] ?? map[1]
      return {
        outputs: [
          { label: 'Molecule', value: mol, numeric: idx },
          { label: 'Geometry', value: geom, numeric: ang },
          { label: 'Bond Angle', value: `${ang.toFixed(2)}°`, numeric: ang },
          { label: 'Scaled Bond', value: `${(len * p.bondScale).toFixed(1)} pm`, numeric: len * p.bondScale },
        ],
        summary: `${mol} minimizes valence electron repulsion in ${geom} symmetry.`,
      }
    }
    case 'bohr-atomic-orbitals': {
      const z = Math.round(p.atomicNumber)
      const names = ['', 'H', 'He', 'Li', 'Be', 'B', 'C', 'N', 'O', 'F', 'Ne']
      const n1 = Math.min(2, z)
      const n2 = Math.max(0, z - 2)
      const nMax = z <= 2 ? 1 : 2
      const eVal = (-13.6 * z * z) / (nMax * nMax)
      return {
        outputs: [
          { label: 'Element', value: `${names[z] || 'Atom'} (Z=${z})`, numeric: z },
          { label: 'Shells (n=1,2)', value: `${n1}, ${n2}`, numeric: nMax },
          { label: 'Hydrogenic Valence E', value: `${eVal.toFixed(1)} eV`, numeric: eVal },
        ],
        summary: `Z=${z} distributes ${n1} core + ${n2} valence electrons across quantized shells.`,
      }
    }
    case 'harmonic-wave-surface': {
      const lam = (2 * Math.PI) / p.frequency
      const peak = p.amplitude * (p.sourceSeparation > 0 ? 2 : 1)
      return {
        outputs: [
          { label: 'Wavelength λ', value: `${lam.toFixed(3)} m`, numeric: lam },
          { label: 'Constructive Peak', value: `${peak.toFixed(2)} m`, numeric: peak },
          { label: 'Sources', value: p.sourceSeparation > 0 ? 'Dual Coherent' : 'Single Radial', numeric: p.sourceSeparation },
        ],
        summary: `λ = 2π/k = ${lam.toFixed(2)} m across ${p.sourceSeparation > 0 ? 'dual-source nodal grid' : 'radial decay'}.`,
      }
    }
    case 'derivative-tangent-explorer': {
      const y0 = 0.4
      const fx0 = p.alpha * p.x0 * p.x0 + p.beta * y0 * y0
      const fxh = p.alpha * (p.x0 + p.stepH) ** 2 + p.beta * y0 * y0
      const slope = 2 * p.alpha * p.x0
      const dy = 2 * p.beta * y0
      const secant = (fxh - fx0) / p.stepH
      const err = Math.abs(secant - slope)
      return {
        outputs: [
          { label: 'Exact ∂f/∂x', value: slope.toFixed(4), numeric: slope },
          { label: 'Secant Slope', value: secant.toFixed(4), numeric: secant },
          { label: 'Secant Error', value: err.toFixed(4), numeric: err },
          { label: 'Gradient ∇f', value: `(${slope.toFixed(2)}, ${dy.toFixed(2)})`, numeric: Math.hypot(slope, dy) },
        ],
        summary: `Tangent slope at x₀=${p.x0.toFixed(1)} is ${slope.toFixed(3)}; secant differs by ${err.toFixed(3)}.`,
      }
    }
    case 'matrix-linear-transform': {
      const det = p.scaleX * p.scaleY
      const rad = (p.yawDeg * Math.PI) / 180
      const m00 = Math.cos(rad) * p.scaleX
      const m10 = Math.sin(rad) * p.scaleX
      const m01 = Math.cos(rad) * p.shearXY - Math.sin(rad) * p.scaleY
      const m11 = Math.sin(rad) * p.shearXY + Math.cos(rad) * p.scaleY
      return {
        outputs: [
          { label: 'Determinant det(A)', value: det.toFixed(3), numeric: det },
          { label: 'Rank Status', value: Math.abs(det) < 1e-4 ? 'Singular (2D Collapse)' : 'Invertible', numeric: Math.abs(det) },
          { label: "i' Column", value: `(${m00.toFixed(2)}, ${m10.toFixed(2)}, 0)`, numeric: Math.hypot(m00, m10) },
          { label: "j' Column", value: `(${m01.toFixed(2)}, ${m11.toFixed(2)}, 0)`, numeric: Math.hypot(m01, m11) },
        ],
        summary: `Volume factor |det(A)| = ${Math.abs(det).toFixed(2)}; shear keeps volume invariant.`,
      }
    }
    case 'dna-double-helix': {
      const bp = Math.round(p.basePairs)
      const len = (bp - 1) * 0.34
      const turns = (bp * p.twistDeg) / 360
      return {
        outputs: [
          { label: 'Axial Length', value: `${len.toFixed(2)} nm`, numeric: len },
          { label: 'Helical Turns', value: `${turns.toFixed(2)}`, numeric: turns },
          { label: 'Pitch / Turn', value: `${(360 / p.twistDeg).toFixed(1)} bp`, numeric: 360 / p.twistDeg },
        ],
        summary: `${bp} base pairs form ${turns.toFixed(2)} helical turns spanning ${len.toFixed(2)} nm.`,
      }
    }
    case 'neuron-action-potential': {
      const vInit = -70 + p.stimulusMv
      const fires = vInit >= -55
      const peak = fires ? 30 : vInit
      const vel = fires ? 15 * p.myelination : 0
      return {
        outputs: [
          { label: 'Initial Membrane V', value: `${vInit.toFixed(1)} mV`, numeric: vInit },
          { label: 'Threshold (-55 mV)', value: fires ? 'FIRES (+30 mV Spike)' : 'Sub-threshold', numeric: fires ? 1 : 0 },
          { label: 'Conduction Speed', value: `${vel.toFixed(1)} m/s`, numeric: vel },
          { label: 'Peak Voltage', value: `${peak.toFixed(1)} mV`, numeric: peak },
        ],
        summary: fires ? `Action potential fires at ${vel.toFixed(1)} m/s.` : 'Input below -55 mV threshold decays locally.',
      }
    }
    case 'binary-search-tree-3d': {
      const target = Math.round(p.targetKey)
      const tree: Record<number, [number | null, number | null]> = {
        50: [30, 70], 30: [20, 40], 70: [60, 80], 20: [10, null], 40: [null, null],
        60: [55, 65], 80: [null, 90], 10: [null, null], 55: [null, null], 65: [null, null], 90: [null, null],
      }
      const path: number[] = []
      let cur: number | null = 50
      let found = false
      while (cur !== null) {
        path.push(cur)
        if (cur === target) {
          found = true
          break
        }
        const branch: [number | null, number | null] = tree[cur]
        cur = target < cur ? branch[0] : branch[1]
      }
      return {
        outputs: [
          { label: 'Visited Path', value: path.join(' → '), numeric: path.length },
          { label: 'Comparisons', value: `${path.length} step(s)`, numeric: path.length },
          { label: 'Result', value: found ? `Found ${target}` : `${target} Absent`, numeric: found ? 1 : 0 },
        ],
        summary: `Visited ${path.join(' -> ')} in ${path.length} comparisons.`,
      }
    }
    case 'neural-network-forward': {
      const z = p.w1 * p.x1 + p.w2 * p.x2 + p.bias
      const sig = 1 / (1 + Math.exp(-Math.max(-30, Math.min(30, z))))
      const relu = Math.max(0, z)
      return {
        outputs: [
          { label: 'Pre-Activation z', value: z.toFixed(3), numeric: z },
          { label: 'Sigmoid σ(z)', value: `${(sig * 100).toFixed(1)}% (${sig.toFixed(3)})`, numeric: sig },
          { label: 'ReLU(z)', value: relu.toFixed(3), numeric: relu },
          { label: 'Classification', value: sig >= 0.5 ? 'Positive (1)' : 'Negative (0)', numeric: sig >= 0.5 ? 1 : 0 },
        ],
        summary: `z = ${z.toFixed(2)} gives ${(sig * 100).toFixed(1)}% activation confidence.`,
      }
    }
  }
}
