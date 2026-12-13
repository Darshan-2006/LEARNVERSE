import { Line } from '@react-three/drei'
import { useFrame } from '@react-three/fiber'
import * as React from 'react'
import * as THREE from 'three'
import type { SceneCommonProps } from './PhysicsAstronomyScenes'

export function MoleculeScene({
  params,
  paused,
  stepTick,
  selectedId,
  onSelectObject,
}: SceneCommonProps) {
  const rotationSpeed = params.rotationSpeed ?? 0.4
  const bondScale = params.bondScale ?? 1.0
  const preset = Math.round(params.geometryPreset ?? 1)

  const groupRef = React.useRef<THREE.Group>(null)

  React.useEffect(() => {
    if (groupRef.current) groupRef.current.rotation.y += 0.35
  }, [stepTick])

  const spec = React.useMemo(() => {
    const d = 1.65 * bondScale
    if (preset === 2) {
      // NH3 trigonal pyramidal (107 deg)
      return {
        center: { label: 'Nitrogen N (sp³)', color: '#2563eb', angle: '107.0°' },
        lonePair: [0, d * 0.9, 0] as [number, number, number],
        ligands: [0, 1, 2].map((i) => {
          const a = (i * 2 * Math.PI) / 3
          return {
            id: `h-${i + 1}`,
            label: `Hydrogen H${i + 1}`,
            color: '#e2e8f0',
            pos: [Math.cos(a) * d * 0.9, -d * 0.4, Math.sin(a) * d * 0.9] as [number, number, number],
          }
        }),
      }
    }
    if (preset === 3) {
      // BF3 trigonal planar (120 deg)
      return {
        center: { label: 'Boron B (sp²)', color: '#f59e0b', angle: '120.0°' },
        lonePair: null,
        ligands: [0, 1, 2].map((i) => {
          const a = (i * 2 * Math.PI) / 3
          return {
            id: `f-${i + 1}`,
            label: `Fluorine F${i + 1}`,
            color: '#22c55e',
            pos: [Math.cos(a) * d, 0, Math.sin(a) * d] as [number, number, number],
          }
        }),
      }
    }
    if (preset === 4) {
      // CO2 linear (180 deg)
      return {
        center: { label: 'Carbon C (sp)', color: '#334155', angle: '180.0°' },
        lonePair: null,
        ligands: [
          { id: 'o-1', label: 'Oxygen O1', color: '#ef4444', pos: [-d, 0, 0] as [number, number, number] },
          { id: 'o-2', label: 'Oxygen O2', color: '#ef4444', pos: [d, 0, 0] as [number, number, number] },
        ],
      }
    }
    // CH4 tetrahedral (109.47 deg)
    const raw: Array<[number, number, number]> = [
      [1, 1, 1],
      [1, -1, -1],
      [-1, 1, -1],
      [-1, -1, 1],
    ]
    return {
      center: { label: 'Carbon Central Atom (sp³)', color: '#334155', angle: '109.5°' },
      lonePair: null,
      ligands: raw.map(([x, y, z], idx) => {
        const len = Math.hypot(x, y, z)
        return {
          id: `h-${idx + 1}`,
          label: `Hydrogen Atom H${idx + 1}`,
          color: '#e2e8f0',
          pos: [(x / len) * d, (y / len) * d, (z / len) * d] as [number, number, number],
        }
      }),
    }
  }, [bondScale, preset])

  useFrame((_, delta) => {
    if (!paused && groupRef.current) {
      groupRef.current.rotation.y += delta * rotationSpeed
    }
  })

  return (
    <group ref={groupRef}>
      <mesh
        onClick={(e) => {
          e.stopPropagation()
          onSelectObject({
            id: 'carbon-core',
            name: spec.center.label,
            category: 'Central Atom',
            metrics: [
              { label: 'Bond Angle', value: spec.center.angle },
              { label: 'Bond Scale', value: `${bondScale.toFixed(2)}×` },
            ],
            notes: 'Electron domain repulsion minimizes spatial energy in ℝ³.',
          })
        }}
      >
        <sphereGeometry args={[0.5, 32, 32]} />
        <meshStandardMaterial color={selectedId === 'carbon-core' ? '#38bdf8' : spec.center.color} roughness={0.3} />
      </mesh>

      {spec.lonePair && (
        <group>
          <Line points={[[0, 0, 0], spec.lonePair]} color="#a855f7" lineWidth={2} />
          <mesh position={spec.lonePair}>
            <sphereGeometry args={[0.25, 20, 20]} />
            <meshStandardMaterial color="#a855f7" transparent opacity={0.55} />
          </mesh>
        </group>
      )}

      {spec.ligands.map((lig) => (
        <group key={lig.id}>
          <Line points={[[0, 0, 0], lig.pos]} color="#94a3b8" lineWidth={3} />
          <mesh
            position={lig.pos}
            onClick={(e) => {
              e.stopPropagation()
              onSelectObject({
                id: lig.id,
                name: lig.label,
                category: 'Covalent Ligand',
                metrics: [{ label: 'Relative Length', value: `${bondScale.toFixed(2)}×` }],
                notes: 'Terminal bonded atom arranged at VSEPR equilibrium symmetry.',
              })
            }}
          >
            <sphereGeometry args={[0.28, 28, 28]} />
            <meshStandardMaterial color={selectedId === lig.id ? '#22d3ee' : lig.color} roughness={0.25} />
          </mesh>
        </group>
      ))}
    </group>
  )
}

export function BohrAtomScene({
  params,
  paused,
  stepTick,
  selectedId,
  onSelectObject,
}: SceneCommonProps) {
  const z = Math.max(1, Math.min(10, Math.round(params.atomicNumber ?? 6)))
  const rate = params.orbitRate ?? 1.0
  const n1 = Math.min(2, z)
  const n2 = Math.max(0, z - 2)
  const phaseRef = React.useRef(0)
  const shell1Ref = React.useRef<THREE.Group>(null)
  const shell2Ref = React.useRef<THREE.Group>(null)

  React.useEffect(() => {
    phaseRef.current += 0.3
  }, [stepTick])

  useFrame((_, delta) => {
    if (!paused) phaseRef.current += delta * rate
    if (shell1Ref.current) shell1Ref.current.rotation.y = phaseRef.current * 1.4
    if (shell2Ref.current) shell2Ref.current.rotation.y = -phaseRef.current * 0.75
  })

  const ring1 = React.useMemo(() => {
    const pts: Array<[number, number, number]> = []
    for (let i = 0; i <= 64; i++) {
      const a = (i / 64) * Math.PI * 2
      pts.push([Math.cos(a) * 1.35, 0, Math.sin(a) * 1.35])
    }
    return pts
  }, [])
  const ring2 = React.useMemo(() => {
    const pts: Array<[number, number, number]> = []
    for (let i = 0; i <= 72; i++) {
      const a = (i / 72) * Math.PI * 2
      pts.push([Math.cos(a) * 2.65, 0, Math.sin(a) * 2.65])
    }
    return pts
  }, [])

  return (
    <group rotation={[0.35, 0, 0.15]}>
      <mesh
        onClick={(e) => {
          e.stopPropagation()
          onSelectObject({
            id: 'atom-nucleus',
            name: `Nucleus (Z = ${z} Protons)`,
            category: 'Atomic Core',
            metrics: [{ label: 'Electrons', value: `n1=${n1}, n2=${n2}` }],
            notes: 'Strong electrostatic nuclear attraction lowers energy as E_n = -13.6 Z^2 / n^2 eV.',
          })
        }}
      >
        <sphereGeometry args={[0.42, 28, 28]} />
        <meshStandardMaterial color={selectedId === 'atom-nucleus' ? '#fca5a5' : '#ef4444'} />
      </mesh>

      <Line points={ring1} color="#64748b" lineWidth={1.2} />
      <group ref={shell1Ref}>
        {Array.from({ length: n1 }).map((_, idx) => {
          const a = (idx / n1) * Math.PI * 2
          return (
            <mesh key={idx} position={[Math.cos(a) * 1.35, 0, Math.sin(a) * 1.35]}>
              <sphereGeometry args={[0.14, 16, 16]} />
              <meshStandardMaterial color="#38bdf8" emissive="#0284c7" emissiveIntensity={0.5} />
            </mesh>
          )
        })}
      </group>

      {n2 > 0 && (
        <>
          <Line points={ring2} color="#475569" lineWidth={1.2} />
          <group ref={shell2Ref} rotation={[0.25, 0, -0.2]}>
            {Array.from({ length: n2 }).map((_, idx) => {
              const a = (idx / n2) * Math.PI * 2
              return (
                <mesh key={idx} position={[Math.cos(a) * 2.65, 0, Math.sin(a) * 2.65]}>
                  <sphereGeometry args={[0.14, 16, 16]} />
                  <meshStandardMaterial color="#22d3ee" emissive="#0891b2" emissiveIntensity={0.5} />
                </mesh>
              )
            })}
          </group>
        </>
      )}
    </group>
  )
}

export function WaveSurfaceScene({
  params,
  paused,
  stepTick,
  selectedId,
  onSelectObject,
}: SceneCommonProps) {
  const frequency = params.frequency ?? 1.6
  const amplitude = params.amplitude ?? 0.75
  const sep = params.sourceSeparation ?? 1.6
  const phaseRef = React.useRef(0)

  React.useEffect(() => {
    phaseRef.current += 0.45
  }, [stepTick])

  const geometry = React.useMemo(() => {
    const geo = new THREE.PlaneGeometry(5.6, 5.6, 44, 44)
    geo.rotateX(-Math.PI / 2)
    return geo
  }, [])

  React.useEffect(() => {
    return () => {
      geometry.dispose()
    }
  }, [geometry])

  useFrame((_, delta) => {
    if (!paused) {
      phaseRef.current += delta * 2.0
    }
    const pos = geometry.attributes.position as THREE.BufferAttribute
    const half = sep / 2
    for (let i = 0; i < pos.count; i++) {
      const x = pos.getX(i)
      const z = pos.getZ(i)
      const r1 = Math.hypot(x + half, z)
      let y = Math.sin(r1 * frequency - phaseRef.current) * amplitude * Math.exp(-r1 * 0.16)
      if (sep > 0) {
        const r2 = Math.hypot(x - half, z)
        y += Math.sin(r2 * frequency - phaseRef.current) * amplitude * Math.exp(-r2 * 0.16)
      }
      pos.setY(i, y * 0.65)
    }
    pos.needsUpdate = true
    geometry.computeVertexNormals()
  })

  return (
    <group>
      <mesh
        geometry={geometry}
        onClick={(e) => {
          e.stopPropagation()
          onSelectObject({
            id: 'wave-manifold',
            name: 'Harmonic Radial Wave Surface',
            category: 'Scalar Field z(x, y, t)',
            metrics: [
              { label: 'Wavenumber k', value: `${frequency.toFixed(2)} rad/m` },
              { label: 'Amplitude A', value: `${amplitude.toFixed(2)} m` },
            ],
            notes: 'Superposition of coherent radial wave sources.',
          })
        }}
      >
        <meshStandardMaterial color={selectedId === 'wave-manifold' ? '#38bdf8' : '#2563eb'} wireframe />
      </mesh>
      <mesh position={[-sep / 2, 0.2, 0]}>
        <sphereGeometry args={[0.16, 20, 20]} />
        <meshStandardMaterial color="#22d3ee" emissive="#0891b2" emissiveIntensity={0.5} />
      </mesh>
      {sep > 0 && (
        <mesh position={[sep / 2, 0.2, 0]}>
          <sphereGeometry args={[0.16, 20, 20]} />
          <meshStandardMaterial color="#a855f7" emissive="#7e22ce" emissiveIntensity={0.5} />
        </mesh>
      )}
    </group>
  )
}

export function DerivativeTangentScene({
  params,
  selectedId,
  onSelectObject,
}: SceneCommonProps) {
  const alpha = params.alpha ?? 0.4
  const beta = params.beta ?? -0.3
  const x0 = params.x0 ?? 0.8
  const h = params.stepH ?? 0.6
  const y0 = 0.4

  const z0 = alpha * x0 * x0 + beta * y0 * y0
  const dx = 2 * alpha * x0
  const x1 = x0 + h
  const z1 = alpha * x1 * x1 + beta * y0 * y0

  const geometry = React.useMemo(() => {
    const geo = new THREE.PlaneGeometry(4.4, 4.4, 34, 34)
    geo.rotateX(-Math.PI / 2)
    const pos = geo.attributes.position as THREE.BufferAttribute
    for (let i = 0; i < pos.count; i++) {
      const gx = pos.getX(i)
      const gz = pos.getZ(i)
      pos.setY(i, alpha * gx * gx + beta * gz * gz)
    }
    pos.needsUpdate = true
    geo.computeVertexNormals()
    return geo
  }, [alpha, beta])

  React.useEffect(() => () => geometry.dispose(), [geometry])

  const tangentPts: Array<[number, number, number]> = [
    [x0 - 1.1, z0 - dx * 1.1, y0],
    [x0 + 1.1, z0 + dx * 1.1, y0],
  ]

  return (
    <group>
      <mesh geometry={geometry}>
        <meshStandardMaterial color="#38bdf8" wireframe />
      </mesh>
      <Line points={tangentPts} color="#f59e0b" lineWidth={3} />
      <Line points={[[x0, z0, y0], [x1, z1, y0]]} color="#22c55e" lineWidth={2.5} />

      <mesh
        position={[x0, z0, y0]}
        onClick={(e) => {
          e.stopPropagation()
          onSelectObject({
            id: 'tangent-pt',
            name: `Tangent Point (x₀=${x0.toFixed(1)}, y₀=0.4)`,
            category: 'SymPy Exact Derivative',
            metrics: [
              { label: '∂f/∂x', value: dx.toFixed(3) },
              { label: 'f(x₀, y₀)', value: z0.toFixed(3) },
            ],
            notes: 'Amber tangent line reflects exact analytical partial derivative 2*alpha*x0.',
          })
        }}
      >
        <sphereGeometry args={[0.16, 20, 20]} />
        <meshStandardMaterial color={selectedId === 'tangent-pt' ? '#fde047' : '#f59e0b'} />
      </mesh>

      <mesh position={[x1, z1, y0]}>
        <sphereGeometry args={[0.13, 18, 18]} />
        <meshStandardMaterial color="#22c55e" />
      </mesh>
    </group>
  )
}

export function MatrixTransformScene({
  params,
  onSelectObject,
}: SceneCommonProps) {
  const sx = params.scaleX ?? 1.4
  const sy = params.scaleY ?? 1.0
  const sh = params.shearXY ?? 0.5
  const yaw = ((params.yawDeg ?? 15) * Math.PI) / 180

  const matrix = React.useMemo(() => {
    const c = Math.cos(yaw)
    const s = Math.sin(yaw)
    const m = new THREE.Matrix4()
    m.set(
      c * sx, c * sh - s * sy, 0, 0,
      s * sx, s * sh + c * sy, 0, 0,
      0, 0, 1, 0,
      0, 0, 0, 1,
    )
    return m
  }, [sx, sy, sh, yaw])

  const iPrime: [number, number, number] = [Math.cos(yaw) * sx * 1.4, Math.sin(yaw) * sx * 1.4, 0]
  const jPrime: [number, number, number] = [
    (Math.cos(yaw) * sh - Math.sin(yaw) * sy) * 1.4,
    (Math.sin(yaw) * sh + Math.cos(yaw) * sy) * 1.4,
    0,
  ]

  return (
    <group>
      {/* Unit reference ghost */}
      <mesh position={[0.7, 0.7, 0.7]}>
        <boxGeometry args={[1.4, 1.4, 1.4]} />
        <meshStandardMaterial color="#475569" wireframe transparent opacity={0.35} />
      </mesh>

      {/* Transformed Parallelepiped */}
      <group matrixAutoUpdate={false} matrix={matrix}>
        <mesh
          position={[0.7, 0.7, 0.7]}
          onClick={(e) => {
            e.stopPropagation()
            onSelectObject({
              id: 'matrix-cube',
              name: 'Transformed Parallelepiped',
              category: 'Linear Image A(I)',
              metrics: [{ label: 'det(A)', value: (sx * sy).toFixed(3) }],
              notes: 'Volume scales proportionally with |det(A)|.',
            })
          }}
        >
          <boxGeometry args={[1.4, 1.4, 1.4]} />
          <meshStandardMaterial color="#38bdf8" transparent opacity={0.42} roughness={0.25} />
        </mesh>
      </group>

      <Line points={[[0, 0, 0], iPrime]} color="#ef4444" lineWidth={3.5} />
      <Line points={[[0, 0, 0], jPrime]} color="#22c55e" lineWidth={3.5} />
      <Line points={[[0, 0, 0], [0, 0, 1.4]]} color="#3b82f6" lineWidth={3.5} />
    </group>
  )
}

export function DnaHelixScene({
  params,
  paused,
  stepTick,
  onSelectObject,
}: SceneCommonProps) {
  const count = Math.max(8, Math.min(24, Math.round(params.basePairs ?? 14)))
  const twist = ((params.twistDeg ?? 34.3) * Math.PI) / 180
  const spin = params.rotationSpeed ?? 0.35
  const groupRef = React.useRef<THREE.Group>(null)

  React.useEffect(() => {
    if (groupRef.current) groupRef.current.rotation.y += 0.35
  }, [stepTick])

  useFrame((_, delta) => {
    if (!paused && groupRef.current) groupRef.current.rotation.y += delta * spin
  })

  const pairs = React.useMemo(() => {
    return Array.from({ length: count }).map((_, i) => {
      const y = (i - (count - 1) / 2) * 0.28
      const a = i * twist
      const r = 1.05
      const p1: [number, number, number] = [Math.cos(a) * r, y, Math.sin(a) * r]
      const p2: [number, number, number] = [-Math.cos(a) * r, y, -Math.sin(a) * r]
      return { i, p1, p2, rungColor: i % 2 === 0 ? '#22c55e' : '#eab308' }
    })
  }, [count, twist])

  return (
    <group ref={groupRef}>
      {pairs.map((bp) => (
        <group key={bp.i}>
          <Line points={[bp.p1, bp.p2]} color={bp.rungColor} lineWidth={2.5} />
          <mesh
            position={bp.p1}
            onClick={(e) => {
              e.stopPropagation()
              onSelectObject({
                id: `bp-${bp.i}`,
                name: `Base Pair Step #${bp.i + 1}`,
                category: bp.i % 2 === 0 ? 'A – T Complementary Pair' : 'G – C Complementary Pair',
                metrics: [{ label: 'Rise', value: '0.34 nm/bp' }],
                notes: 'Antiparallel sugar-phosphate backbones linked by hydrogen-bonded base pairs.',
              })
            }}
          >
            <sphereGeometry args={[0.13, 14, 14]} />
            <meshStandardMaterial color="#38bdf8" />
          </mesh>
          <mesh position={bp.p2}>
            <sphereGeometry args={[0.13, 14, 14]} />
            <meshStandardMaterial color="#f472b6" />
          </mesh>
        </group>
      ))}
    </group>
  )
}

export function NeuronActionScene({
  params,
  paused,
  stepTick,
  onSelectObject,
}: SceneCommonProps) {
  const stim = params.stimulusMv ?? 22
  const myelin = params.myelination ?? 2.5
  const fires = -70 + stim >= -55
  const pulseRef = React.useRef<THREE.Mesh>(null)
  const progRef = React.useRef(0)

  React.useEffect(() => {
    progRef.current = (progRef.current + 0.15) % 1
  }, [stepTick])

  useFrame((_, delta) => {
    if (!paused) {
      progRef.current = (progRef.current + delta * 0.28 * myelin) % 1
    }
    if (pulseRef.current) {
      pulseRef.current.position.x = -2.2 + progRef.current * 4.8
      pulseRef.current.visible = fires
    }
  })

  return (
    <group>
      {/* Soma */}
      <mesh
        position={[-2.5, 0, 0]}
        onClick={(e) => {
          e.stopPropagation()
          onSelectObject({
            id: 'neuron-soma',
            name: 'Neuron Soma (Trigger Zone)',
            category: 'Cellular Body',
            metrics: [
              { label: 'Depolarization', value: `${(-70 + stim).toFixed(1)} mV` },
              { label: 'Firing Status', value: fires ? 'Action Potential Active' : 'Sub-threshold' },
            ],
            notes: 'Action potential propagates along myelinated nodes only above -55 mV threshold.',
          })
        }}
      >
        <sphereGeometry args={[0.62, 24, 24]} />
        <meshStandardMaterial color="#38bdf8" />
      </mesh>

      {/* Axon shaft + Myelin segments */}
      <Line points={[[-2.0, 0, 0], [2.7, 0, 0]]} color="#94a3b8" lineWidth={3} />
      {[-1.2, -0.1, 1.0, 2.0].map((x, idx) => (
        <mesh key={idx} position={[x, 0, 0]} rotation={[0, 0, Math.PI / 2]}>
          <cylinderGeometry args={[0.24, 0.24, 0.72, 16]} />
          <meshStandardMaterial color="#e2e8f0" transparent opacity={0.35} />
        </mesh>
      ))}
      {/* Axon Terminal */}
      <mesh position={[2.8, 0, 0]}>
        <sphereGeometry args={[0.32, 20, 20]} />
        <meshStandardMaterial color="#a855f7" />
      </mesh>
      {/* Travelling impulse packet */}
      <mesh ref={pulseRef} position={[-2.0, 0, 0]}>
        <sphereGeometry args={[0.3, 20, 20]} />
        <meshStandardMaterial color="#fbbf24" emissive="#f59e0b" emissiveIntensity={0.9} />
      </mesh>
    </group>
  )
}

interface BstNodeSpec {
  key: number
  pos: [number, number, number]
  left?: number
  right?: number
}

const BST_LAYOUT: Record<number, BstNodeSpec> = {
  50: { key: 50, pos: [0, 2.0, 0], left: 30, right: 70 },
  30: { key: 30, pos: [-2.0, 0.8, 0], left: 20, right: 40 },
  70: { key: 70, pos: [2.0, 0.8, 0], left: 60, right: 80 },
  20: { key: 20, pos: [-3.0, -0.5, 0], left: 10 },
  40: { key: 40, pos: [-1.1, -0.5, 0] },
  60: { key: 60, pos: [1.1, -0.5, 0], left: 55, right: 65 },
  80: { key: 80, pos: [3.0, -0.5, 0], right: 90 },
  10: { key: 10, pos: [-3.5, -1.7, 0] },
  55: { key: 55, pos: [0.5, -1.7, 0] },
  65: { key: 65, pos: [1.7, -1.7, 0] },
  90: { key: 90, pos: [3.5, -1.7, 0] },
}

export function BinarySearchTreeScene({
  params,
  onSelectObject,
}: SceneCommonProps) {
  const target = Math.round(params.targetKey ?? 65)
  const spread = params.spread ?? 1.0

  const visitedSet = React.useMemo(() => {
    const s = new Set<number>()
    let cur: number | undefined = 50
    while (cur !== undefined) {
      s.add(cur)
      if (cur === target) break
      const node: BstNodeSpec = BST_LAYOUT[cur]
      cur = target < cur ? node.left : node.right
    }
    return s
  }, [target])

  const posOf = (n: BstNodeSpec): [number, number, number] => [n.pos[0] * spread, n.pos[1], n.pos[2]]

  return (
    <group>
      {Object.values(BST_LAYOUT).map((node) => {
        const p = posOf(node)
        const isHit = node.key === target
        const isVisited = visitedSet.has(node.key)
        return (
          <group key={node.key}>
            {node.left && (
              <Line
                points={[p, posOf(BST_LAYOUT[node.left])]}
                color={isVisited && visitedSet.has(node.left) ? '#fbbf24' : '#475569'}
                lineWidth={isVisited && visitedSet.has(node.left) ? 3 : 1.5}
              />
            )}
            {node.right && (
              <Line
                points={[p, posOf(BST_LAYOUT[node.right])]}
                color={isVisited && visitedSet.has(node.right) ? '#fbbf24' : '#475569'}
                lineWidth={isVisited && visitedSet.has(node.right) ? 3 : 1.5}
              />
            )}
            <mesh
              position={p}
              onClick={(e) => {
                e.stopPropagation()
                onSelectObject({
                  id: `bst-${node.key}`,
                  name: `BST Node (${node.key})`,
                  category: isHit ? 'Target Located' : isVisited ? 'Visited Probe' : 'Unvisited Node',
                  metrics: [{ label: 'Subtree Rule', value: 'left < key < right' }],
                  notes: 'Each step halves remaining search range in balanced trees.',
                })
              }}
            >
              <sphereGeometry args={[0.26, 22, 22]} />
              <meshStandardMaterial color={isHit ? '#22c55e' : isVisited ? '#fbbf24' : '#38bdf8'} />
            </mesh>
          </group>
        )
      })}
    </group>
  )
}

export function NeuralNetworkScene({
  params,
  onSelectObject,
}: SceneCommonProps) {
  const x1 = params.x1 ?? 1.1
  const x2 = params.x2 ?? -0.4
  const w1 = params.w1 ?? 1.8
  const w2 = params.w2 ?? -1.2
  const bias = params.bias ?? 0.2
  const z = w1 * x1 + w2 * x2 + bias
  const sig = 1 / (1 + Math.exp(-Math.max(-30, Math.min(30, z))))

  const inputs: Array<[number, number, number]> = [[-2.6, 0.9, 0], [-2.6, -0.9, 0]]
  const hidden: Array<[number, number, number]> = [[0, 1.5, 0], [0, 0, 0], [0, -1.5, 0]]
  const outPos: [number, number, number] = [2.6, 0, 0]

  return (
    <group>
      {inputs.map((inp, iIdx) =>
        hidden.map((hid, hIdx) => {
          const weight = iIdx === 0 ? w1 : w2
          return (
            <Line
              key={`ih-${iIdx}-${hIdx}`}
              points={[inp, hid]}
              color={weight >= 0 ? '#22c55e' : '#ef4444'}
              lineWidth={Math.max(1, Math.min(5, Math.abs(weight) * 1.4))}
            />
          )
        }),
      )}
      {hidden.map((hid, hIdx) => (
        <Line key={`ho-${hIdx}`} points={[hid, outPos]} color={sig >= 0.5 ? '#38bdf8' : '#94a3b8'} lineWidth={2.5} />
      ))}

      {inputs.map((pos, idx) => (
        <mesh key={`in-${idx}`} position={pos}>
          <sphereGeometry args={[0.28, 22, 22]} />
          <meshStandardMaterial color="#94a3b8" />
        </mesh>
      ))}
      {hidden.map((pos, idx) => (
        <mesh key={`hid-${idx}`} position={pos}>
          <sphereGeometry args={[0.26, 22, 22]} />
          <meshStandardMaterial color="#60a5fa" />
        </mesh>
      ))}
      <mesh
        position={outPos}
        onClick={(e) => {
          e.stopPropagation()
          onSelectObject({
            id: 'nn-output',
            name: 'Output Sigmoid Neuron σ(z)',
            category: 'Forward Pass Output',
            metrics: [
              { label: 'Pre-Activation z', value: z.toFixed(3) },
              { label: 'σ(z)', value: `${(sig * 100).toFixed(1)}%` },
            ],
            notes: 'Linear combination z = w1*x1 + w2*x2 + b passed through non-linear sigmoid.',
          })
        }}
      >
        <sphereGeometry args={[0.38, 28, 28]} />
        <meshStandardMaterial color="#38bdf8" emissive="#0284c7" emissiveIntensity={sig} />
      </mesh>
    </group>
  )
}
