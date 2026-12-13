import { OrbitControls } from '@react-three/drei'
import { Canvas } from '@react-three/fiber'
import * as React from 'react'
import type { OrbitControls as OrbitControlsImpl } from 'three-stdlib'
import {
  LAB_SIMULATIONS_BY_SLUG,
  type LabSceneSlug,
} from '@/engines/simulation/simulationCatalog'
import { Lab2DFallback } from './Lab2DFallback'
import {
  BinarySearchTreeScene,
  BohrAtomScene,
  DerivativeTangentScene,
  DnaHelixScene,
  MatrixTransformScene,
  MoleculeScene,
  NeuralNetworkScene,
  NeuronActionScene,
  WaveSurfaceScene,
} from './scenes/ChemMathBioCsScenes'
import {
  ElectricCircuitScene,
  HarmonicOscillatorScene,
  LunarPhasesEclipseScene,
  OrbitalScene,
  ProjectileMotionScene,
  SolarSystemOrreryScene,
} from './scenes/PhysicsAstronomyScenes'

export interface SelectedLabObject {
  id: string
  name: string
  category: string
  metrics: Array<{ label: string; value: string }>
  notes: string
}

export type { LabSceneSlug }

interface LabThreeEngineProps {
  sceneSlug: LabSceneSlug
  params: Record<string, number>
  paused: boolean
  stepTick?: number
  resetCameraNonce?: number
  showLabels?: boolean
  force2DFallback?: boolean
  selectedId: string | null
  onSelectObject: (obj: SelectedLabObject) => void
}

function CameraController({
  resetCameraNonce,
}: {
  resetCameraNonce: number
}) {
  const controlsRef = React.useRef<OrbitControlsImpl>(null)

  React.useEffect(() => {
    if (resetCameraNonce > 0 && controlsRef.current) {
      controlsRef.current.reset()
    }
  }, [resetCameraNonce])

  return (
    <OrbitControls
      ref={controlsRef}
      enableDamping
      dampingFactor={0.08}
      minDistance={2.2}
      maxDistance={18}
    />
  )
}

export function LabThreeEngine({
  sceneSlug,
  params,
  paused,
  stepTick = 0,
  resetCameraNonce = 0,
  showLabels = true,
  force2DFallback = false,
  selectedId,
  onSelectObject,
}: LabThreeEngineProps) {
  const [webglLost, setWebglLost] = React.useState(false)

  React.useEffect(() => {
    if (!force2DFallback) {
      setWebglLost(false)
    }
  }, [force2DFallback])

  const showFallback = force2DFallback || webglLost
  const legendItems = LAB_SIMULATIONS_BY_SLUG[sceneSlug]?.legend ?? []

  const common = {
    params,
    paused,
    stepTick,
    selectedId,
    onSelectObject,
  }

  return (
    <div className="w-full h-full min-h-[380px] rounded-2xl overflow-hidden bg-[#0a101d] relative touch-none">
      {showFallback && (
        <div className="w-full h-full">
          <Lab2DFallback
            sceneSlug={sceneSlug}
            params={params}
            reason={webglLost ? 'WebGL context unavailable' : '2D schematic mode'}
          />
        </div>
      )}
      <div className={showFallback ? 'hidden' : 'w-full h-full'}>
        <Canvas
          frameloop={paused || showFallback ? 'demand' : 'always'}
          style={{ width: '100%', height: '100%', display: 'block' }}
          camera={{ position: [5.5, 4.2, 6.2], fov: 45 }}
          dpr={[1, 1.75]}
          gl={{ antialias: true, powerPreference: 'high-performance' }}
          onCreated={({ gl }) => {
            gl.domElement.addEventListener('webglcontextlost', (e) => {
              e.preventDefault()
              setWebglLost(true)
            })
            gl.domElement.addEventListener('webglcontextrestored', () => {
              setWebglLost(false)
            })
          }}
        >
          <color attach="background" args={['#0a101d']} />
          <ambientLight intensity={0.68} />
          <directionalLight position={[6, 8, 5]} intensity={1.3} />
          <pointLight position={[-4, -3, -4]} intensity={0.5} color="#38bdf8" />
          <gridHelper args={[12, 12, '#1e293b', '#111827']} position={[0, -1.7, 0]} />

          {sceneSlug === 'orbital-kepler-sandbox' && <OrbitalScene {...common} />}
          {sceneSlug === 'projectile-motion-lab' && <ProjectileMotionScene {...common} />}
          {sceneSlug === 'simple-harmonic-oscillator' && <HarmonicOscillatorScene {...common} />}
          {sceneSlug === 'electric-circuit-rc' && <ElectricCircuitScene {...common} />}
          {sceneSlug === 'solar-system-orrery' && <SolarSystemOrreryScene {...common} />}
          {sceneSlug === 'lunar-phases-eclipse' && <LunarPhasesEclipseScene {...common} />}
          {sceneSlug === 'molecular-geometry-explorer' && <MoleculeScene {...common} />}
          {sceneSlug === 'bohr-atomic-orbitals' && <BohrAtomScene {...common} />}
          {sceneSlug === 'harmonic-wave-surface' && <WaveSurfaceScene {...common} />}
          {sceneSlug === 'derivative-tangent-explorer' && <DerivativeTangentScene {...common} />}
          {sceneSlug === 'matrix-linear-transform' && <MatrixTransformScene {...common} />}
          {sceneSlug === 'dna-double-helix' && <DnaHelixScene {...common} />}
          {sceneSlug === 'neuron-action-potential' && <NeuronActionScene {...common} />}
          {sceneSlug === 'binary-search-tree-3d' && <BinarySearchTreeScene {...common} />}
          {sceneSlug === 'neural-network-forward' && <NeuralNetworkScene {...common} />}

          <CameraController resetCameraNonce={resetCameraNonce} />
        </Canvas>
        {showLabels && legendItems.length > 0 && (
          <div className="absolute bottom-14 left-3 flex flex-wrap gap-1.5 pointer-events-none">
            {legendItems.map((item) => (
              <span
                key={item.label}
                className="inline-flex items-center gap-1.5 px-2 py-0.5 rounded-lg bg-black/70 text-[10px] text-slate-200 border border-white/10"
              >
                <span
                  className="w-2 h-2 rounded-full"
                  style={{ backgroundColor: item.color }}
                />
                {item.label}
              </span>
            ))}
          </div>
        )}
      </div>
    </div>
  )
}
