import { Line } from '@react-three/drei'
import { useFrame } from '@react-three/fiber'
import * as React from 'react'
import * as THREE from 'three'
import type { SelectedLabObject } from '../LabThreeEngine'

export interface SceneCommonProps {
  params: Record<string, number>
  paused: boolean
  stepTick: number
  selectedId: string | null
  onSelectObject: (obj: SelectedLabObject) => void
}

export function OrbitalScene({
  params,
  paused,
  stepTick,
  selectedId,
  onSelectObject,
}: SceneCommonProps) {
  const speed = params.speed ?? 1.0
  const inclination = params.inclination ?? 14
  const stellarMass = params.stellarMass ?? 1.0
  const eccentricity = params.eccentricity ?? 0.28

  const innerRef = React.useRef<THREE.Mesh>(null)
  const outerRef = React.useRef<THREE.Mesh>(null)
  const angleRef = React.useRef(0)

  React.useEffect(() => {
    angleRef.current += 0.35
  }, [stepTick])

  const innerOrbitPoints = React.useMemo(() => {
    const pts: Array<[number, number, number]> = []
    const a = 2.5
    const b = a * Math.sqrt(Math.max(0.2, 1 - eccentricity * eccentricity))
    const c = a * eccentricity
    for (let i = 0; i <= 96; i++) {
      const t = (i / 96) * Math.PI * 2
      pts.push([Math.cos(t) * a - c, 0, Math.sin(t) * b])
    }
    return pts
  }, [eccentricity])

  const outerOrbitPoints = React.useMemo(() => {
    const pts: Array<[number, number, number]> = []
    const rad = (inclination * Math.PI) / 180
    for (let i = 0; i <= 128; i++) {
      const t = (i / 128) * Math.PI * 2
      pts.push([Math.cos(t) * 4.2, Math.sin(t) * Math.sin(rad) * 2.2, Math.sin(t) * 3.6 * Math.cos(rad)])
    }
    return pts
  }, [inclination])

  useFrame((_, delta) => {
    if (!paused) {
      angleRef.current += delta * speed * Math.sqrt(stellarMass)
    }
    const a = 2.5
    const b = a * Math.sqrt(Math.max(0.2, 1 - eccentricity * eccentricity))
    const c = a * eccentricity
    const t1 = angleRef.current * 1.35
    const t2 = angleRef.current * 0.68
    const rad = (inclination * Math.PI) / 180
    if (innerRef.current) {
      innerRef.current.position.set(Math.cos(t1) * a - c, 0, Math.sin(t1) * b)
      if (!paused) innerRef.current.rotation.y += delta * 0.8
    }
    if (outerRef.current) {
      outerRef.current.position.set(
        Math.cos(t2) * 4.2,
        Math.sin(t2) * Math.sin(rad) * 2.2,
        Math.sin(t2) * 3.6 * Math.cos(rad),
      )
      if (!paused) outerRef.current.rotation.y += delta * 0.5
    }
  })

  return (
    <group>
      <mesh
        onClick={(e) => {
          e.stopPropagation()
          onSelectObject({
            id: 'central-star',
            name: 'Central Gravitational Body (1.0 M☉)',
            category: 'Gravity Focus',
            metrics: [
              { label: 'Stellar Mass', value: `${stellarMass.toFixed(1)} M☉` },
              { label: 'Potential', value: 'Φ(r) = -GM / r' },
            ],
            notes: 'Acts as one focus of all bound elliptical trajectories.',
          })
        }}
      >
        <sphereGeometry args={[0.55 + stellarMass * 0.12, 36, 36]} />
        <meshStandardMaterial
          color={selectedId === 'central-star' ? '#fbbf24' : '#f59e0b'}
          emissive="#d97706"
          emissiveIntensity={0.65}
          roughness={0.25}
        />
      </mesh>

      <Line points={innerOrbitPoints} color="#38bdf8" lineWidth={1.5} transparent opacity={0.6} />
      <Line points={outerOrbitPoints} color="#60a5fa" lineWidth={1.3} transparent opacity={0.45} />

      <mesh
        ref={innerRef}
        position={[2.5, 0, 0]}
        onClick={(e) => {
          e.stopPropagation()
          onSelectObject({
            id: 'inner-planet',
            name: 'Inner Terrestrial Orbiter',
            category: `Elliptical Orbit (e = ${eccentricity.toFixed(2)})`,
            metrics: [
              { label: 'Semi-major axis', value: '2.50 AU (scaled)' },
              { label: 'Eccentricity', value: eccentricity.toFixed(2) },
            ],
            notes: 'Sweeps equal areas in equal intervals per Kepler’s Second Law.',
          })
        }}
      >
        <sphereGeometry args={[0.26, 32, 32]} />
        <meshStandardMaterial color={selectedId === 'inner-planet' ? '#22d3ee' : '#0284c7'} roughness={0.35} />
      </mesh>

      <mesh
        ref={outerRef}
        position={[4.2, 0, 0]}
        onClick={(e) => {
          e.stopPropagation()
          onSelectObject({
            id: 'outer-planet',
            name: 'Inclined Outer Body',
            category: 'Inclined Keplerian Orbit',
            metrics: [
              { label: 'Inclination', value: `${inclination.toFixed(0)}°` },
              { label: 'Time scale', value: `${speed.toFixed(1)}×` },
            ],
            notes: 'Demonstrates 3D orbital plane inclination relative to the ecliptic.',
          })
        }}
      >
        <sphereGeometry args={[0.34, 32, 32]} />
        <meshStandardMaterial color={selectedId === 'outer-planet' ? '#a5b4fc' : '#4f46e5'} roughness={0.4} />
      </mesh>
    </group>
  )
}

export function ProjectileMotionScene({
  params,
  paused,
  stepTick,
  selectedId,
  onSelectObject,
}: SceneCommonProps) {
  const v0 = params.velocity ?? 18
  const angle = params.angle ?? 45
  const g = params.gravity ?? 9.81
  const y0 = params.height ?? 1.0
  const theta = (angle * Math.PI) / 180
  const vx = v0 * Math.cos(theta)
  const vy0 = v0 * Math.sin(theta)
  const tFlight = (vy0 + Math.sqrt(vy0 * vy0 + 2 * g * y0)) / g
  const range = vx * tFlight
  const scale = 7.5 / Math.max(12, range)
  const tApex = vy0 / g
  const yApex = y0 + (vy0 * vy0) / (2 * g)

  const ballRef = React.useRef<THREE.Mesh>(null)
  const clockRef = React.useRef(0)

  React.useEffect(() => {
    clockRef.current = (clockRef.current + 0.25) % tFlight
  }, [stepTick, tFlight])

  const pathPoints = React.useMemo(() => {
    const pts: Array<[number, number, number]> = []
    for (let i = 0; i <= 64; i++) {
      const t = (i / 64) * tFlight
      const x = vx * t * scale - 3.6
      const y = (y0 + vy0 * t - 0.5 * g * t * t) * scale - 1.2
      pts.push([x, y, 0])
    }
    return pts
  }, [tFlight, vx, vy0, g, y0, scale])

  useFrame((_, delta) => {
    if (!paused) {
      clockRef.current = (clockRef.current + delta * 1.1) % Math.max(0.2, tFlight)
    }
    const t = clockRef.current
    if (ballRef.current) {
      ballRef.current.position.set(
        vx * t * scale - 3.6,
        (y0 + vy0 * t - 0.5 * g * t * t) * scale - 1.2,
        0,
      )
    }
  })

  return (
    <group>
      {/* Ground plane rail */}
      <Line points={[[-4.2, -1.2, 0], [4.5, -1.2, 0]]} color="#475569" lineWidth={2} />
      <Line points={pathPoints} color="#2563eb" lineWidth={2.5} />

      {/* Launch platform */}
      <mesh position={[-3.6, (y0 * scale) / 2 - 1.2, 0]}>
        <boxGeometry args={[0.45, Math.max(0.2, y0 * scale), 0.45]} />
        <meshStandardMaterial color="#334155" />
      </mesh>

      {/* Apex Marker */}
      <mesh
        position={[vx * tApex * scale - 3.6, yApex * scale - 1.2, 0]}
        onClick={(e) => {
          e.stopPropagation()
          onSelectObject({
            id: 'projectile-apex',
            name: 'Parabolic Trajectory Apex',
            category: 'Peak Elevation',
            metrics: [
              { label: 'Max Height H', value: `${yApex.toFixed(2)} m` },
              { label: 'vy at Apex', value: '0.00 m/s' },
            ],
            notes: 'Vertical velocity vanishes instantaneously at peak elevation.',
          })
        }}
      >
        <octahedronGeometry args={[0.18]} />
        <meshStandardMaterial color={selectedId === 'projectile-apex' ? '#fde047' : '#f59e0b'} />
      </mesh>

      {/* Moving Projectile */}
      <mesh
        ref={ballRef}
        onClick={(e) => {
          e.stopPropagation()
          onSelectObject({
            id: 'projectile-mass',
            name: 'Ballistic Projectile',
            category: 'Kinematics Body',
            metrics: [
              { label: 'Horizontal Range', value: `${range.toFixed(2)} m` },
              { label: 'Flight Time', value: `${tFlight.toFixed(2)} s` },
            ],
            notes: 'Follows exact x(t)=v0*cos(theta)*t and y(t)=y0+v0*sin(theta)*t-0.5*g*t^2.',
          })
        }}
      >
        <sphereGeometry args={[0.24, 28, 28]} />
        <meshStandardMaterial color={selectedId === 'projectile-mass' ? '#67e8f9' : '#22d3ee'} />
      </mesh>
    </group>
  )
}

export function HarmonicOscillatorScene({
  params,
  paused,
  stepTick,
  selectedId,
  onSelectObject,
}: SceneCommonProps) {
  const mass = params.mass ?? 2.0
  const k = params.stiffness ?? 18.0
  const amp = params.amplitude ?? 1.2
  const damping = params.damping ?? 0.15
  const w0 = Math.sqrt(k / mass)
  const zeta = damping / (2 * Math.sqrt(k * mass))

  const blockRef = React.useRef<THREE.Mesh>(null)
  const springRef = React.useRef<THREE.Mesh>(null)
  const timeRef = React.useRef(0)

  React.useEffect(() => {
    timeRef.current += 0.25
  }, [stepTick])

  useFrame((_, delta) => {
    if (!paused) {
      timeRef.current += delta
    }
    const t = timeRef.current % 16
    const env = Math.exp(-zeta * w0 * t)
    const x = amp * env * Math.cos(w0 * t)
    const yPos = -0.3 + x * 0.9
    if (blockRef.current) {
      blockRef.current.position.y = yPos
    }
    if (springRef.current) {
      const topY = 2.4
      const span = Math.max(0.5, topY - yPos)
      springRef.current.position.y = (topY + yPos) / 2
      springRef.current.scale.set(1, span / 2.4, 1)
    }
  })

  return (
    <group>
      {/* Top Fixed Anchor Beam */}
      <mesh position={[0, 2.55, 0]}>
        <boxGeometry args={[2.6, 0.28, 0.9]} />
        <meshStandardMaterial color="#334155" />
      </mesh>
      {/* Equilibrium reference ring */}
      <Line points={[[-1.8, -0.3, 0], [1.8, -0.3, 0]]} color="#22c55e" lineWidth={1.5} />

      {/* Spring Cylinder Column */}
      <mesh ref={springRef} position={[0, 1.05, 0]}>
        <cylinderGeometry args={[0.16, 0.16, 2.4, 16, 8, true]} />
        <meshStandardMaterial color="#94a3b8" wireframe />
      </mesh>

      {/* Oscillating Block */}
      <mesh
        ref={blockRef}
        position={[0, -0.3, 0]}
        onClick={(e) => {
          e.stopPropagation()
          onSelectObject({
            id: 'shm-mass',
            name: `Oscillating Block (${mass.toFixed(1)} kg)`,
            category: 'Harmonic Oscillator',
            metrics: [
              { label: 'Frequency ω₀', value: `${w0.toFixed(2)} rad/s` },
              { label: 'Damping ζ', value: zeta.toFixed(3) },
            ],
            notes: 'Restoring force F = -kx exchanges kinetic and elastic potential energy smoothly.',
          })
        }}
      >
        <boxGeometry args={[0.75 + mass * 0.05, 0.75 + mass * 0.05, 0.75 + mass * 0.05]} />
        <meshStandardMaterial color={selectedId === 'shm-mass' ? '#22d3ee' : '#0891b2'} roughness={0.3} />
      </mesh>
    </group>
  )
}

export function ElectricCircuitScene({
  params,
  paused,
  stepTick,
  selectedId,
  onSelectObject,
}: SceneCommonProps) {
  const vs = params.voltage ?? 12
  const r = params.resistance ?? 120
  const cap = params.capacitance ?? 4.0
  const elapsed = params.elapsedTime ?? 0.5
  const tau = r * (cap / 1000)
  const iInst = (vs / r) * Math.exp(-elapsed / tau)
  const chargeRatio = 1 - Math.exp(-elapsed / tau)

  const phaseRef = React.useRef(0)
  const beadsRef = React.useRef<THREE.Group>(null)

  React.useEffect(() => {
    phaseRef.current += 0.2
  }, [stepTick])

  const loopPts: Array<[number, number, number]> = [
    [-2.4, -1.0, 0], [-2.4, 1.2, 0], [2.4, 1.2, 0], [2.4, -1.0, 0], [-2.4, -1.0, 0],
  ]

  useFrame((_, delta) => {
    if (!paused) {
      phaseRef.current += delta * Math.max(0.1, iInst * 12)
    }
    if (beadsRef.current) {
      const children = beadsRef.current.children
      for (let i = 0; i < children.length; i++) {
        const u = ((phaseRef.current + i / children.length) % 1 + 1) % 1
        // Map u around rectangular loop perimeter
        const perim = u * 4
        let x = 0
        let y = 0
        if (perim < 1) {
          x = -2.4
          y = -1.0 + perim * 2.2
        } else if (perim < 2) {
          x = -2.4 + (perim - 1) * 4.8
          y = 1.2
        } else if (perim < 3) {
          x = 2.4
          y = 1.2 - (perim - 2) * 2.2
        } else {
          x = 2.4 - (perim - 3) * 4.8
          y = -1.0
        }
        children[i].position.set(x, y, 0)
      }
    }
  })

  return (
    <group>
      <Line points={loopPts} color="#64748b" lineWidth={2.5} />

      {/* DC Voltage Battery */}
      <mesh
        position={[-2.4, 0.1, 0]}
        onClick={(e) => {
          e.stopPropagation()
          onSelectObject({
            id: 'dc-source',
            name: `DC Supply (${vs.toFixed(1)} V)`,
            category: 'Voltage Source',
            metrics: [
              { label: 'Supply EMF', value: `${vs.toFixed(1)} V` },
              { label: 'Peak Current I0', value: `${((vs / r) * 1000).toFixed(1)} mA` },
            ],
            notes: 'Drives charge accumulation until capacitor reaches source potential.',
          })
        }}
      >
        <cylinderGeometry args={[0.35, 0.35, 0.9, 24]} />
        <meshStandardMaterial color={selectedId === 'dc-source' ? '#f87171' : '#dc2626'} />
      </mesh>

      {/* Series Resistor */}
      <mesh
        position={[0, 1.2, 0]}
        rotation={[0, 0, Math.PI / 2]}
        onClick={(e) => {
          e.stopPropagation()
          onSelectObject({
            id: 'resistor-r',
            name: `Resistor (${r.toFixed(0)} Ω)`,
            category: 'Ohmic Load',
            metrics: [
              { label: 'Resistance R', value: `${r.toFixed(0)} Ω` },
              { label: 'Instant I(t)', value: `${(iInst * 1000).toFixed(2)} mA` },
            ],
            notes: 'Limits peak current according to I = V/R and sets time constant τ = RC.',
          })
        }}
      >
        <cylinderGeometry args={[0.24, 0.24, 1.1, 20]} />
        <meshStandardMaterial color={selectedId === 'resistor-r' ? '#fcd34d' : '#d97706'} />
      </mesh>

      {/* Capacitor Plates */}
      <group
        position={[2.4, 0.1, 0]}
        onClick={(e) => {
          e.stopPropagation()
          onSelectObject({
            id: 'capacitor-c',
            name: `Capacitor (${cap.toFixed(1)} mF)`,
            category: 'Charge Storage',
            metrics: [
              { label: 'Time Constant τ', value: `${tau.toFixed(3)} s` },
              { label: 'Charge %', value: `${(chargeRatio * 100).toFixed(1)}%` },
            ],
            notes: 'Stores electrostatic energy across dielectric plates as Vc(t) = Vs(1 - e^(-t/τ)).',
          })
        }}
      >
        <mesh position={[0, 0.16, 0]}>
          <boxGeometry args={[0.75, 0.1, 0.55]} />
          <meshStandardMaterial color="#38bdf8" emissive="#0284c7" emissiveIntensity={chargeRatio} />
        </mesh>
        <mesh position={[0, -0.16, 0]}>
          <boxGeometry args={[0.75, 0.1, 0.55]} />
          <meshStandardMaterial color="#38bdf8" emissive="#0284c7" emissiveIntensity={chargeRatio} />
        </mesh>
      </group>

      {/* Animated Current Electron Beads */}
      <group ref={beadsRef}>
        {Array.from({ length: 10 }).map((_, idx) => (
          <mesh key={idx}>
            <sphereGeometry args={[0.09, 12, 12]} />
            <meshStandardMaterial color="#38bdf8" emissive="#38bdf8" emissiveIntensity={0.6} />
          </mesh>
        ))}
      </group>
    </group>
  )
}

const ORRERY_PLANETS = [
  { id: 'mercury', name: 'Mercury', rOrb: 1.2, radius: 0.12, periodYr: 0.241, color: '#94a3b8' },
  { id: 'venus', name: 'Venus', rOrb: 1.75, radius: 0.19, periodYr: 0.615, color: '#fbbf24' },
  { id: 'earth', name: 'Earth', rOrb: 2.35, radius: 0.21, periodYr: 1.0, color: '#38bdf8' },
  { id: 'mars', name: 'Mars', rOrb: 3.0, radius: 0.16, periodYr: 1.881, color: '#ef4444' },
  { id: 'jupiter', name: 'Jupiter', rOrb: 4.15, radius: 0.36, periodYr: 11.86, color: '#f97316' },
]

export function SolarSystemOrreryScene({
  params,
  paused,
  stepTick,
  selectedId,
  onSelectObject,
}: SceneCommonProps) {
  const rate = params.yearsPerSec ?? 0.4
  const tilt = ((params.axialTilt ?? 15) * Math.PI) / 180
  const yearRef = React.useRef(0)
  const meshesRef = React.useRef<Array<THREE.Mesh | null>>([])

  React.useEffect(() => {
    yearRef.current += 0.1
  }, [stepTick])

  useFrame((_, delta) => {
    if (!paused) yearRef.current += delta * rate
    ORRERY_PLANETS.forEach((pl, idx) => {
      const m = meshesRef.current[idx]
      if (m) {
        const ang = (yearRef.current / pl.periodYr) * Math.PI * 2
        m.position.set(Math.cos(ang) * pl.rOrb, 0, Math.sin(ang) * pl.rOrb)
      }
    })
  })

  return (
    <group rotation={[tilt * 0.45, 0, 0]}>
      <mesh
        onClick={(e) => {
          e.stopPropagation()
          onSelectObject({
            id: 'orrery-sun',
            name: 'Sun (G-type Main Sequence)',
            category: 'Heliocentric Origin',
            metrics: [{ label: 'Mass', value: '1.0 M☉' }],
            notes: 'Drives planetary orbital angular velocity omega = 2*pi / a^(3/2).',
          })
        }}
      >
        <sphereGeometry args={[0.58, 32, 32]} />
        <meshStandardMaterial color="#f59e0b" emissive="#d97706" emissiveIntensity={0.8} />
      </mesh>

      {ORRERY_PLANETS.map((pl, idx) => {
        const ringPts: Array<[number, number, number]> = []
        for (let i = 0; i <= 72; i++) {
          const a = (i / 72) * Math.PI * 2
          ringPts.push([Math.cos(a) * pl.rOrb, 0, Math.sin(a) * pl.rOrb])
        }
        return (
          <group key={pl.id}>
            <Line points={ringPts} color="#334155" lineWidth={1} />
            <mesh
              ref={(el) => {
                meshesRef.current[idx] = el
              }}
              position={[pl.rOrb, 0, 0]}
              onClick={(e) => {
                e.stopPropagation()
                onSelectObject({
                  id: pl.id,
                  name: pl.name,
                  category: 'Heliocentric Planet',
                  metrics: [
                    { label: 'Orbital Year', value: `${pl.periodYr} Earth yr` },
                  ],
                  notes: 'Orbital period scales with semi-major axis to the 3/2 power.',
                })
              }}
            >
              <sphereGeometry args={[pl.radius, 24, 24]} />
              <meshStandardMaterial
                color={selectedId === pl.id ? '#ffffff' : pl.color}
                roughness={0.4}
              />
            </mesh>
          </group>
        )
      })}
    </group>
  )
}

export function LunarPhasesEclipseScene({
  params,
  selectedId,
  onSelectObject,
}: SceneCommonProps) {
  const phi = ((params.phaseAngle ?? 110) * Math.PI) / 180
  const tilt = ((params.nodeTilt ?? 5.1) * Math.PI) / 180
  const rOrbit = 3.2
  const mx = Math.cos(phi) * rOrbit
  const my = Math.sin(phi) * Math.sin(tilt) * 1.4
  const mz = Math.sin(phi) * rOrbit * Math.cos(tilt)

  const orbitPts = React.useMemo(() => {
    const pts: Array<[number, number, number]> = []
    for (let i = 0; i <= 72; i++) {
      const t = (i / 72) * Math.PI * 2
      pts.push([Math.cos(t) * rOrbit, Math.sin(t) * Math.sin(tilt) * 1.4, Math.sin(t) * rOrbit * Math.cos(tilt)])
    }
    return pts
  }, [tilt])

  return (
    <group>
      {/* Earth */}
      <mesh
        onClick={(e) => {
          e.stopPropagation()
          onSelectObject({
            id: 'earth-center',
            name: 'Earth Reference Frame',
            category: 'Planet',
            metrics: [{ label: 'Shadow Cone', value: 'Antisolar (-X)' }],
            notes: 'Solar rays arrive parallel from +X direction.',
          })
        }}
      >
        <sphereGeometry args={[0.75, 32, 32]} />
        <meshStandardMaterial color={selectedId === 'earth-center' ? '#67e8f9' : '#0284c7'} />
      </mesh>

      <Line points={orbitPts} color="#64748b" lineWidth={1.3} />
      {/* Sun directional indicator rays on +X */}
      <Line points={[[4.8, 0.8, 0], [3.8, 0.8, 0]]} color="#fbbf24" lineWidth={2} />
      <Line points={[[4.8, 0, 0], [3.8, 0, 0]]} color="#fbbf24" lineWidth={2} />
      <Line points={[[4.8, -0.8, 0], [3.8, -0.8, 0]]} color="#fbbf24" lineWidth={2} />

      {/* Moon */}
      <mesh
        position={[mx, my, mz]}
        onClick={(e) => {
          e.stopPropagation()
          onSelectObject({
            id: 'moon-body',
            name: 'Earth’s Moon',
            category: 'Lunar Phase Body',
            metrics: [{ label: 'Phase Angle', value: `${(params.phaseAngle ?? 110).toFixed(0)}°` }],
            notes: 'Eclipses occur only when syzygy aligns near an orbital node (tilt ~0°).',
          })
        }}
      >
        <sphereGeometry args={[0.32, 28, 28]} />
        <meshStandardMaterial color={selectedId === 'moon-body' ? '#f8fafc' : '#cbd5e1'} roughness={0.7} />
      </mesh>
    </group>
  )
}
