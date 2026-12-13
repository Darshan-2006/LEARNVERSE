import { ContactShadows, Environment, Lightformer, OrbitControls } from '@react-three/drei'
import { Canvas, useFrame, useThree } from '@react-three/fiber'
import * as React from 'react'
import * as THREE from 'three'
import type { DynamicSceneSpec, SceneComponentSpec } from '@/types/api'

interface DynamicProceduralSceneProps {
  spec: DynamicSceneSpec
  params: Record<string, number>
  explodedFactor: number
  isPlaying: boolean
  selectedComponentId: string | null
  onSelectComponent: (componentId: string) => void
  resetSignal: number
  twoDFallback: boolean
  cutawayEnabled?: boolean
  assemblyStage?: number | null
  onCaptureReady?: (captureFn: () => string | null) => void
}

function numParam(obj: Record<string, unknown> | undefined, key: string, fallback: number): number {
  const val = obj?.[key]
  return typeof val === 'number' && Number.isFinite(val) ? val : fallback
}

function arrParam(obj: Record<string, unknown> | undefined, key: string): number[][] {
  const val = obj?.[key]
  if (!Array.isArray(val)) return []
  return val.filter((row): row is number[] => Array.isArray(row) && row.length >= 2)
}

function buildLatheGeometry(params: Record<string, unknown>): THREE.LatheGeometry {
  const rawProfile = arrParam(params, 'profile')
  const pts: THREE.Vector2[] =
    rawProfile.length >= 3
      ? rawProfile.map((p) => new THREE.Vector2(Math.max(0.01, Number(p[0]) || 0.2), Number(p[1]) || 0))
      : [
          new THREE.Vector2(0.05, -1.2),
          new THREE.Vector2(0.75, -0.9),
          new THREE.Vector2(1.05, -0.1),
          new THREE.Vector2(0.85, 0.7),
          new THREE.Vector2(0.55, 1.2),
        ]
  const segs = Math.max(20, Math.min(64, Math.round(numParam(params, 'segments', 44))))
  const geom = new THREE.LatheGeometry(pts, segs)
  geom.computeVertexNormals()
  return geom
}

function buildCutawayShellGeometry(
  params: Record<string, unknown>,
  cutawayEnabled: boolean,
): THREE.ExtrudeGeometry | THREE.CylinderGeometry {
  const outerR = Math.max(0.25, numParam(params, 'radius_outer', numParam(params, 'radius', 1.45)))
  const innerR = Math.max(0.08, Math.min(outerR * 0.94, numParam(params, 'radius_inner', outerR * 0.87)))
  const height = Math.max(0.3, numParam(params, 'height', 2.4))
  const arcAngle = cutawayEnabled
    ? Math.min(Math.PI * 1.1, numParam(params, 'arc_angle', 3.25))
    : Math.max(3.6, Math.min(Math.PI * 1.45, numParam(params, 'arc_angle', 4.15)))
  const startAngle = 0.28 * Math.PI
  const endAngle = startAngle + arcAngle

  const shape = new THREE.Shape()
  shape.absarc(0, 0, outerR, startAngle, endAngle, false)
  shape.lineTo(innerR * Math.cos(endAngle), innerR * Math.sin(endAngle))
  shape.absarc(0, 0, innerR, endAngle, startAngle, true)
  shape.closePath()

  const geom = new THREE.ExtrudeGeometry(shape, {
    depth: height,
    bevelEnabled: true,
    bevelThickness: 0.025,
    bevelSize: 0.02,
    bevelSegments: 2,
    curveSegments: 42,
  })
  geom.translate(0, 0, -height / 2)
  geom.rotateX(Math.PI / 2)
  geom.computeVertexNormals()
  return geom
}

function buildGearGeometry(params: Record<string, unknown>): THREE.ExtrudeGeometry {
  const teeth = Math.max(8, Math.min(36, Math.round(numParam(params, 'teeth', 16))))
  const outerR = Math.max(0.3, numParam(params, 'radius', 1.0))
  const rootR = outerR * 0.8
  const boreR = outerR * 0.28
  const thickness = Math.max(0.08, numParam(params, 'thickness', 0.28))

  const shape = new THREE.Shape()
  const step = (Math.PI * 2) / teeth
  for (let i = 0; i < teeth; i++) {
    const a0 = i * step
    const a1 = a0 + step * 0.2
    const a2 = a0 + step * 0.32
    const a3 = a0 + step * 0.52
    const a4 = a0 + step * 0.65
    if (i === 0) shape.moveTo(rootR * Math.cos(a0), rootR * Math.sin(a0))
    else shape.lineTo(rootR * Math.cos(a0), rootR * Math.sin(a0))
    shape.lineTo(rootR * Math.cos(a1), rootR * Math.sin(a1))
    shape.lineTo(outerR * Math.cos(a2), outerR * Math.sin(a2))
    shape.lineTo(outerR * Math.cos(a3), outerR * Math.sin(a3))
    shape.lineTo(rootR * Math.cos(a4), rootR * Math.sin(a4))
  }
  shape.closePath()
  const hole = new THREE.Path()
  hole.absarc(0, 0, boreR, 0, Math.PI * 2, true)
  shape.holes.push(hole)

  const geom = new THREE.ExtrudeGeometry(shape, {
    depth: thickness,
    bevelEnabled: true,
    bevelThickness: 0.02,
    bevelSize: 0.015,
    bevelSegments: 2,
  })
  geom.translate(0, 0, -thickness / 2)
  geom.computeVertexNormals()
  return geom
}

function buildOrganicChamberGeometry(params: Record<string, unknown>): THREE.SphereGeometry {
  const rx = Math.max(0.2, numParam(params, 'radius_x', numParam(params, 'radius', 0.85)))
  const ry = Math.max(0.2, numParam(params, 'radius_y', rx * 1.25))
  const rz = Math.max(0.2, numParam(params, 'radius_z', rx * 0.9))
  const geom = new THREE.SphereGeometry(1, 36, 28)
  const pos = geom.attributes.position
  for (let i = 0; i < pos.count; i++) {
    let x = pos.getX(i)
    let y = pos.getY(i)
    let z = pos.getZ(i)
    const n = 1 + 0.08 * Math.sin(y * 3.1 + x * 2.2) + 0.05 * Math.cos(z * 4.0)
    // Taper gently toward bottom apex
    const taper = y < 0 ? 1 + 0.16 * y : 1.0
    x = x * rx * n * Math.max(0.55, taper)
    y = y * ry * n
    z = z * rz * n * Math.max(0.55, taper)
    pos.setXYZ(i, x, y, z)
  }
  geom.computeVertexNormals()
  return geom
}

function buildParametricSurfaceGeometry(
  params: Record<string, unknown>,
  simParams: Record<string, number>,
): THREE.PlaneGeometry {
  const width = numParam(params, 'width', 6.0)
  const depth = numParam(params, 'depth', 6.0)
  const freq = Number(simParams.frequency ?? simParams.wave_number ?? 1.8)
  const amp = Number(simParams.amplitude ?? 0.65)
  const geom = new THREE.PlaneGeometry(width, depth, 48, 48)
  geom.rotateX(-Math.PI / 2)
  const pos = geom.attributes.position
  for (let i = 0; i < pos.count; i++) {
    const x = pos.getX(i)
    const z = pos.getZ(i)
    const r = Math.sqrt(x * x + z * z)
    const y = amp * 0.55 * Math.cos(r * freq * 1.4) * Math.exp(-r * 0.28)
    pos.setY(i, y)
  }
  geom.computeVertexNormals()
  return geom
}

const ACCRETION_VERT = /* glsl */ `
  varying vec2 vUv;
  varying vec3 vPos;
  void main() {
    vUv = uv;
    vPos = position;
    gl_Position = projectionMatrix * modelViewMatrix * vec4(position, 1.0);
  }
`

const ACCRETION_FRAG = /* glsl */ `
  uniform float uTime;
  uniform float uInner;
  uniform float uOuter;
  uniform vec3 uBaseColor;
  varying vec2 vUv;
  varying vec3 vPos;

  void main() {
    float r = length(vPos.xy);
    float normR = clamp((r - uInner) / max(0.01, (uOuter - uInner)), 0.0, 1.0);
    float angle = atan(vPos.y, vPos.x);
    float spiral = sin(angle * 5.0 - normR * 18.0 + uTime * 2.8) * 0.5 + 0.5;
    float fineBands = sin(normR * 28.0 - uTime * 1.5 + angle * 2.0) * 0.5 + 0.5;
    float doppler = 0.72 + 0.45 * cos(angle + 0.6);

    vec3 innerHot = vec3(1.0, 0.94, 0.78);
    vec3 midGold = mix(uBaseColor, vec3(0.98, 0.55, 0.14), 0.6);
    vec3 outerCrimson = vec3(0.45, 0.10, 0.05);

    vec3 col = mix(innerHot, midGold, smoothstep(0.0, 0.42, normR));
    col = mix(col, outerCrimson, smoothstep(0.45, 1.0, normR));
    col *= (0.7 + 0.65 * spiral * fineBands) * doppler;

    float edgeFade = smoothstep(0.0, 0.08, normR) * (1.0 - smoothstep(0.84, 1.0, normR));
    gl_FragColor = vec4(col * 1.35, edgeFade * 0.94);
  }
`

function ProceduralPart({
  comp,
  params,
  explodedFactor,
  isPlaying,
  selected,
  cutawayEnabled,
  assemblyStage,
  onSelect,
}: {
  comp: SceneComponentSpec
  params: Record<string, number>
  explodedFactor: number
  isPlaying: boolean
  selected: boolean
  cutawayEnabled: boolean
  assemblyStage: number | null
  onSelect: () => void
}) {
  const groupRef = React.useRef<THREE.Group>(null)
  const waveTickRef = React.useRef(0)
  const airflowRef = React.useRef<THREE.Points>(null)

  const sepDir = comp.separation_direction?.length === 3 ? comp.separation_direction : null
  const sepDist = typeof comp.separation_distance === 'number' ? comp.separation_distance : 0
  const targetOffset: [number, number, number] = React.useMemo(() => {
    if (sepDir && sepDist > 0.001) {
      return [sepDir[0] * sepDist, sepDir[1] * sepDist, sepDir[2] * sepDist]
    }
    return comp.exploded_offset
  }, [sepDir, sepDist, comp.exploded_offset])

  const targetPos = React.useMemo(
    () =>
      new THREE.Vector3(
        comp.position[0] + targetOffset[0] * explodedFactor,
        comp.position[1] + targetOffset[1] * explodedFactor,
        comp.position[2] + targetOffset[2] * explodedFactor,
      ),
    [comp.position, targetOffset, explodedFactor],
  )

  const stageOrder = comp.assembly_order ?? 1
  const hiddenByStage = assemblyStage !== null && stageOrder > assemblyStage
  const isGhostCutaway = cutawayEnabled && Boolean(comp.hide_on_cutaway)

  const speedParamKey =
    typeof comp.animation?.speed_param === 'string' ? comp.animation.speed_param : null
  const speedScale = speedParamKey ? Math.max(0.2, Number(params[speedParamKey] ?? 1)) : 1.0

  // Rich procedural geometries
  const tubeGeometry = React.useMemo(() => {
    if (comp.shape !== 'curve_tube' && comp.shape !== 'swept_tube') return null
    const rawPts = arrParam(comp.geometry_params, 'points')
    const vecs: THREE.Vector3[] = rawPts
      .filter((p) => p.length >= 3)
      .map((p) => new THREE.Vector3(Number(p[0]) || 0, Number(p[1]) || 0, Number(p[2]) || 0))
    if (vecs.length < 2) {
      vecs.push(
        new THREE.Vector3(-1.4, -0.2, 0),
        new THREE.Vector3(0, 0.75, 0.2),
        new THREE.Vector3(1.4, -0.1, 0),
      )
    }
    const curve = new THREE.CatmullRomCurve3(vecs)
    const radius = numParam(comp.geometry_params, 'tube_radius', 0.1)
    return new THREE.TubeGeometry(curve, 52, radius, 14, false)
  }, [comp.shape, comp.geometry_params])

  const latheGeometry = React.useMemo(
    () => (comp.shape === 'lathe_profile' ? buildLatheGeometry(comp.geometry_params) : null),
    [comp.shape, comp.geometry_params],
  )

  const cutawayGeometry = React.useMemo(
    () =>
      comp.shape === 'cutaway_shell'
        ? buildCutawayShellGeometry(comp.geometry_params, cutawayEnabled)
        : null,
    [comp.shape, comp.geometry_params, cutawayEnabled],
  )

  const gearGeometry = React.useMemo(
    () => (comp.shape === 'gear_wheel' ? buildGearGeometry(comp.geometry_params) : null),
    [comp.shape, comp.geometry_params],
  )

  const organicGeometry = React.useMemo(
    () => (comp.shape === 'organic_chamber' ? buildOrganicChamberGeometry(comp.geometry_params) : null),
    [comp.shape, comp.geometry_params],
  )

  const surfaceGeometry = React.useMemo(
    () =>
      comp.shape === 'parametric_surface'
        ? buildParametricSurfaceGeometry(comp.geometry_params, params)
        : null,
    [comp.shape, comp.geometry_params, params],
  )

  const helixGeometries = React.useMemo(() => {
    if (comp.shape !== 'helix_strand') return null
    const r = numParam(comp.geometry_params, 'radius', 0.65)
    const h = numParam(comp.geometry_params, 'height', 3.4)
    const turns = numParam(comp.geometry_params, 'turns', 2.5)
    const ptsA: THREE.Vector3[] = []
    const ptsB: THREE.Vector3[] = []
    const steps = 64
    for (let i = 0; i <= steps; i++) {
      const u = i / steps
      const ang = u * turns * Math.PI * 2
      const y = (u - 0.5) * h
      ptsA.push(new THREE.Vector3(r * Math.cos(ang), y, r * Math.sin(ang)))
      ptsB.push(new THREE.Vector3(r * Math.cos(ang + Math.PI), y, r * Math.sin(ang + Math.PI)))
    }
    return {
      a: new THREE.TubeGeometry(new THREE.CatmullRomCurve3(ptsA), 64, 0.065, 10, false),
      b: new THREE.TubeGeometry(new THREE.CatmullRomCurve3(ptsB), 64, 0.065, 10, false),
    }
  }, [comp.shape, comp.geometry_params])

  const harmonics = Math.max(
    1,
    Math.min(12, Math.round(Number(params.harmonics ?? numParam(comp.geometry_params, 'harmonics', 4)))),
  )
  const amplitude = Number(params.amplitude ?? 1.0)
  const frequency = Number(params.frequency ?? 1.5)
  const waveWidth = numParam(comp.geometry_params, 'width', 7.5)
  const waveRadius = numParam(comp.geometry_params, 'tube_radius', 0.07)

  const waveGeometry = React.useMemo(() => {
    if (comp.shape !== 'parametric_wave') return null
    const pts: THREE.Vector3[] = []
    const steps = 64
    for (let i = 0; i <= steps; i++) {
      const u = i / steps
      const x = (u - 0.5) * waveWidth
      let y = 0
      for (let k = 1; k <= harmonics; k++) {
        y += (amplitude / k) * Math.sin(k * frequency * (u * Math.PI * 2) * 0.65)
      }
      pts.push(new THREE.Vector3(x, y * 0.65, 0))
    }
    return new THREE.TubeGeometry(new THREE.CatmullRomCurve3(pts), 72, waveRadius, 10, false)
  }, [comp.shape, harmonics, amplitude, frequency, waveWidth, waveRadius])

  const particlePositions = React.useMemo(() => {
    if (comp.shape !== 'particle_ring') return null
    const count = Math.min(320, Math.max(32, Math.round(numParam(comp.geometry_params, 'count', 140))))
    const innerR = numParam(comp.geometry_params, 'inner_radius', 1.6)
    const outerR = numParam(comp.geometry_params, 'outer_radius', 3.4)
    const arr = new Float32Array(count * 3)
    for (let i = 0; i < count; i++) {
      const theta = (i / count) * Math.PI * 2 * 3.0
      const frac = ((i * 37) % 100) / 100
      const r = innerR + frac * (outerR - innerR)
      const jitterY = (((i * 19) % 100) / 100 - 0.5) * 0.22
      arr[i * 3] = r * Math.cos(theta)
      arr[i * 3 + 1] = jitterY
      arr[i * 3 + 2] = r * Math.sin(theta)
    }
    return arr
  }, [comp.shape, comp.geometry_params])

  const airflowPositions = React.useMemo(() => {
    if (comp.shape !== 'airflow_streamlines') return null
    const count = 96
    const length = numParam(comp.geometry_params, 'length', 5.2)
    const radius = numParam(comp.geometry_params, 'radius', 1.1)
    const arr = new Float32Array(count * 3)
    for (let i = 0; i < count; i++) {
      const angle = (i * 137.5 * Math.PI) / 180
      const r = radius * (0.35 + ((i * 23) % 65) / 100)
      const x = ((i / count) - 0.5) * length
      arr[i * 3] = x
      arr[i * 3 + 1] = r * Math.sin(angle)
      arr[i * 3 + 2] = r * Math.cos(angle)
    }
    return { arr, length }
  }, [comp.shape, comp.geometry_params])

  const accretionUniforms = React.useMemo(
    () => ({
      uTime: { value: 0 },
      uInner: { value: numParam(comp.geometry_params, 'inner_radius', 1.45) },
      uOuter: { value: numParam(comp.geometry_params, 'outer_radius', 4.4) },
      uBaseColor: { value: new THREE.Color(comp.color || '#F59E0B') },
    }),
    [comp.geometry_params, comp.color],
  )

  useFrame((_, delta) => {
    const grp = groupRef.current
    if (!grp) return
    // Smooth damped interpolation toward target exploded position
    grp.position.lerp(targetPos, Math.min(1, delta * 9))

    if (!isPlaying) return
    const dt = Math.min(delta, 0.05) * speedScale
    accretionUniforms.uTime.value += dt

    const rx = Number(comp.animation?.rotate_x ?? 0)
    const ry = Number(comp.animation?.rotate_y ?? 0)
    const rz = Number(comp.animation?.rotate_z ?? 0)
    if (rx) grp.rotation.x += rx * dt
    if (ry) grp.rotation.y += ry * dt
    if (rz) grp.rotation.z += rz * dt
    const pulse = Number(comp.animation?.pulse_amplitude ?? 0)
    if (pulse > 0) {
      waveTickRef.current += dt * 3.0
      const s = 1 + Math.sin(waveTickRef.current) * pulse
      grp.scale.set(comp.scale[0] * s, comp.scale[1] * s, comp.scale[2] * s)
    }

    if (airflowRef.current && airflowPositions) {
      const attr = airflowRef.current.geometry.attributes.position as THREE.BufferAttribute
      const half = airflowPositions.length / 2
      for (let i = 0; i < attr.count; i++) {
        let nx = attr.getX(i) + dt * 2.4
        if (nx > half) nx = -half
        attr.setX(i, nx)
      }
      attr.needsUpdate = true
    }
  })

  if (hiddenByStage) return null

  const effectiveOpacity = isGhostCutaway ? 0.14 : comp.opacity
  const matProps = {
    color: comp.color,
    emissive: selected ? '#FACC15' : comp.emissive || '#000000',
    emissiveIntensity: selected ? 0.55 : comp.emissive_intensity,
    transparent: effectiveOpacity < 0.99 || isGhostCutaway,
    opacity: effectiveOpacity,
    metalness: comp.metalness,
    roughness: comp.roughness,
    clearcoat: comp.clearcoat ?? (comp.metalness > 0.5 ? 0.25 : 0.12),
    clearcoatRoughness: 0.2,
    wireframe: comp.wireframe || isGhostCutaway,
  }

  return (
    <group
      ref={groupRef}
      position={[targetPos.x, targetPos.y, targetPos.z]}
      rotation={comp.rotation}
      scale={comp.scale}
      onClick={(e) => {
        e.stopPropagation()
        onSelect()
      }}
    >
      {comp.shape === 'sphere' && (
        <mesh castShadow receiveShadow>
          <sphereGeometry args={[numParam(comp.geometry_params, 'radius', 0.9), 40, 32]} />
          <meshPhysicalMaterial {...matProps} />
        </mesh>
      )}

      {comp.shape === 'cylinder' && (
        <mesh castShadow receiveShadow>
          <cylinderGeometry
            args={[
              numParam(comp.geometry_params, 'radius_top', 0.7),
              numParam(comp.geometry_params, 'radius_bottom', 0.7),
              numParam(comp.geometry_params, 'height', 1.8),
              36,
            ]}
          />
          <meshPhysicalMaterial {...matProps} />
        </mesh>
      )}

      {(comp.shape === 'cone' || comp.shape === 'cone_frustum') && (
        <mesh castShadow receiveShadow>
          <cylinderGeometry
            args={[
              comp.shape === 'cone' ? 0.02 : numParam(comp.geometry_params, 'radius_top', 0.45),
              numParam(
                comp.geometry_params,
                'radius',
                numParam(comp.geometry_params, 'radius_bottom', 0.9),
              ),
              numParam(comp.geometry_params, 'height', 1.6),
              36,
            ]}
          />
          <meshPhysicalMaterial {...matProps} />
        </mesh>
      )}

      {comp.shape === 'box' && (
        <mesh castShadow receiveShadow>
          <boxGeometry
            args={[
              numParam(comp.geometry_params, 'width', 1.2),
              numParam(comp.geometry_params, 'height', 1.2),
              numParam(comp.geometry_params, 'depth', 1.2),
            ]}
          />
          <meshPhysicalMaterial {...matProps} />
        </mesh>
      )}

      {(comp.shape === 'torus' || comp.shape === 'orbital_ring') && (
        <mesh castShadow receiveShadow>
          <torusGeometry
            args={[
              numParam(comp.geometry_params, 'radius', 1.8),
              numParam(comp.geometry_params, 'tube', 0.12),
              24,
              72,
            ]}
          />
          <meshPhysicalMaterial {...matProps} />
        </mesh>
      )}

      {comp.shape === 'lathe_profile' && latheGeometry && (
        <mesh geometry={latheGeometry} castShadow receiveShadow>
          <meshPhysicalMaterial {...matProps} side={THREE.DoubleSide} />
        </mesh>
      )}

      {comp.shape === 'cutaway_shell' && cutawayGeometry && (
        <mesh geometry={cutawayGeometry} castShadow receiveShadow>
          <meshPhysicalMaterial {...matProps} side={THREE.DoubleSide} />
        </mesh>
      )}

      {comp.shape === 'radial_blades' && (
        <group>
          <mesh rotation={[0, 0, Math.PI / 2]} castShadow receiveShadow>
            <cylinderGeometry
              args={[
                numParam(comp.geometry_params, 'hub_radius', 0.38),
                numParam(comp.geometry_params, 'hub_radius', 0.38) * 0.92,
                numParam(comp.geometry_params, 'chord', 0.34),
                32,
              ]}
            />
            <meshPhysicalMaterial {...matProps} metalness={Math.max(0.7, comp.metalness)} />
          </mesh>
          {Array.from({
            length: Math.max(6, Math.min(28, Math.round(numParam(comp.geometry_params, 'blade_count', 16)))),
          }).map((_, idx, arr) => {
            const hubR = numParam(comp.geometry_params, 'hub_radius', 0.38)
            const tipR = numParam(comp.geometry_params, 'tip_radius', 1.28)
            const chord = numParam(comp.geometry_params, 'chord', 0.26)
            const pitch = numParam(comp.geometry_params, 'pitch', 0.45)
            const span = Math.max(0.15, tipR - hubR)
            const angle = (idx / arr.length) * Math.PI * 2
            const midR = hubR + span / 2
            return (
              <mesh
                key={idx}
                position={[0, midR * Math.cos(angle), midR * Math.sin(angle)]}
                rotation={[angle, pitch, 0]}
                castShadow
                receiveShadow
              >
                <boxGeometry args={[chord, span, 0.045]} />
                <meshPhysicalMaterial {...matProps} />
              </mesh>
            )
          })}
        </group>
      )}

      {comp.shape === 'gear_wheel' && gearGeometry && (
        <mesh geometry={gearGeometry} castShadow receiveShadow>
          <meshPhysicalMaterial {...matProps} />
        </mesh>
      )}

      {comp.shape === 'bearing_ring' && (
        <group>
          <mesh castShadow receiveShadow>
            <torusGeometry args={[numParam(comp.geometry_params, 'radius', 0.95), 0.12, 18, 48]} />
            <meshPhysicalMaterial {...matProps} />
          </mesh>
          <mesh castShadow receiveShadow>
            <torusGeometry args={[numParam(comp.geometry_params, 'radius', 0.95) * 0.68, 0.1, 18, 48]} />
            <meshPhysicalMaterial {...matProps} />
          </mesh>
          {Array.from({
            length: Math.max(6, Math.min(20, Math.round(numParam(comp.geometry_params, 'ball_count', 12)))),
          }).map((_, i, arr) => {
            const r = numParam(comp.geometry_params, 'radius', 0.95) * 0.84
            const a = (i / arr.length) * Math.PI * 2
            return (
              <mesh key={i} position={[r * Math.cos(a), r * Math.sin(a), 0]} castShadow>
                <sphereGeometry args={[r * 0.13, 18, 18]} />
                <meshPhysicalMaterial color="#E2E8F0" metalness={0.92} roughness={0.12} />
              </mesh>
            )
          })}
        </group>
      )}

      {(comp.shape === 'curve_tube' || comp.shape === 'swept_tube') && tubeGeometry && (
        <mesh geometry={tubeGeometry} castShadow receiveShadow>
          <meshPhysicalMaterial {...matProps} />
        </mesh>
      )}

      {comp.shape === 'organic_chamber' && organicGeometry && (
        <mesh geometry={organicGeometry} castShadow receiveShadow>
          <meshPhysicalMaterial {...matProps} clearcoat={0.45} clearcoatRoughness={0.28} />
        </mesh>
      )}

      {comp.shape === 'helix_strand' && helixGeometries && (
        <group>
          <mesh geometry={helixGeometries.a} castShadow>
            <meshPhysicalMaterial {...matProps} />
          </mesh>
          <mesh geometry={helixGeometries.b} castShadow>
            <meshPhysicalMaterial {...matProps} color="#F59E0B" />
          </mesh>
        </group>
      )}

      {comp.shape === 'accretion_disk' && (
        <mesh rotation={[-Math.PI / 2, 0, 0]}>
          <ringGeometry
            args={[
              numParam(comp.geometry_params, 'inner_radius', 1.45),
              numParam(comp.geometry_params, 'outer_radius', 4.4),
              96,
              4,
            ]}
          />
          <shaderMaterial
            vertexShader={ACCRETION_VERT}
            fragmentShader={ACCRETION_FRAG}
            uniforms={accretionUniforms}
            transparent
            depthWrite={false}
            side={THREE.DoubleSide}
          />
        </mesh>
      )}

      {comp.shape === 'gravitational_lens' && (
        <mesh>
          <torusGeometry
            args={[
              numParam(comp.geometry_params, 'radius', 1.65),
              numParam(comp.geometry_params, 'tube', 0.14),
              24,
              96,
            ]}
          />
          <meshBasicMaterial
            color={comp.color || '#FDE68A'}
            transparent
            opacity={0.72}
            blending={THREE.AdditiveBlending}
            depthWrite={false}
          />
        </mesh>
      )}

      {comp.shape === 'polar_jet' && (
        <group>
          <mesh position={[0, numParam(comp.geometry_params, 'height', 3.2) * 0.5, 0]} rotation={[Math.PI, 0, 0]}>
            <coneGeometry
              args={[
                numParam(comp.geometry_params, 'radius', 0.42),
                numParam(comp.geometry_params, 'height', 3.2),
                28,
                1,
                true,
              ]}
            />
            <meshBasicMaterial
              color={comp.color || '#60A5FA'}
              transparent
              opacity={0.48}
              blending={THREE.AdditiveBlending}
              depthWrite={false}
              side={THREE.DoubleSide}
            />
          </mesh>
          <mesh position={[0, -numParam(comp.geometry_params, 'height', 3.2) * 0.5, 0]}>
            <coneGeometry
              args={[
                numParam(comp.geometry_params, 'radius', 0.42),
                numParam(comp.geometry_params, 'height', 3.2),
                28,
                1,
                true,
              ]}
            />
            <meshBasicMaterial
              color={comp.color || '#60A5FA'}
              transparent
              opacity={0.48}
              blending={THREE.AdditiveBlending}
              depthWrite={false}
              side={THREE.DoubleSide}
            />
          </mesh>
        </group>
      )}

      {comp.shape === 'airflow_streamlines' && airflowPositions && (
        <points ref={airflowRef}>
          <bufferGeometry>
            <bufferAttribute attach="attributes-position" args={[airflowPositions.arr, 3]} />
          </bufferGeometry>
          <pointsMaterial
            size={0.14}
            color={selected ? '#FACC15' : comp.color || '#38BDF8'}
            transparent
            opacity={0.85}
          />
        </points>
      )}

      {comp.shape === 'parametric_surface' && surfaceGeometry && (
        <mesh geometry={surfaceGeometry} receiveShadow>
          <meshPhysicalMaterial {...matProps} side={THREE.DoubleSide} />
        </mesh>
      )}

      {comp.shape === 'parametric_wave' && waveGeometry && (
        <mesh geometry={waveGeometry} castShadow>
          <meshPhysicalMaterial {...matProps} />
        </mesh>
      )}

      {comp.shape === 'particle_ring' && particlePositions && (
        <points>
          <bufferGeometry>
            <bufferAttribute attach="attributes-position" args={[particlePositions, 3]} />
          </bufferGeometry>
          <pointsMaterial size={0.13} color={selected ? '#FACC15' : comp.color} />
        </points>
      )}

      {comp.shape === 'bar_array' && (
        <group>
          {Array.from({
            length: Math.min(10, Math.max(3, Math.round(numParam(comp.geometry_params, 'bars', 6)))),
          }).map((_, idx) => {
            const spacing = numParam(comp.geometry_params, 'spacing', 0.6)
            const width = numParam(comp.geometry_params, 'bar_width', 0.35)
            const barH = Math.max(0.25, (amplitude * 1.9) / (idx + 1))
            return (
              <mesh key={idx} position={[(idx - 2) * spacing, barH / 2, 0]} castShadow>
                <boxGeometry args={[width, barH, width]} />
                <meshPhysicalMaterial {...matProps} />
              </mesh>
            )
          })}
        </group>
      )}
    </group>
  )
}

function SceneInner({
  spec,
  params,
  explodedFactor,
  isPlaying,
  selectedComponentId,
  onSelectComponent,
  resetSignal,
  cutawayEnabled = false,
  assemblyStage = null,
  onCaptureReady,
}: Omit<DynamicProceduralSceneProps, 'twoDFallback'>) {
  const controlsRef = React.useRef<{ reset: () => void } | null>(null)
  const { gl, scene, camera } = useThree()

  React.useEffect(() => {
    if (resetSignal > 0) {
      controlsRef.current?.reset()
    }
  }, [resetSignal])

  React.useEffect(() => {
    if (!onCaptureReady) return
    onCaptureReady(() => {
      gl.render(scene, camera)
      return gl.domElement.toDataURL('image/png')
    })
  }, [gl, scene, camera, onCaptureReady])

  return (
    <>
      <color attach="background" args={[spec.background_hex || '#0B1220']} />
      <Environment resolution={256} frames={1}>
        <Lightformer
          form="rect"
          intensity={2.4}
          position={[0, 8, 4]}
          scale={[12, 4, 1]}
          rotation={[Math.PI / 2, 0, 0]}
          color="#F8FAFC"
        />
        <Lightformer
          form="rect"
          intensity={1.6}
          position={[-8, 3, -4]}
          scale={[8, 6, 1]}
          rotation={[0, Math.PI / 2, 0]}
          color="#BAE6FD"
        />
        <Lightformer
          form="rect"
          intensity={1.3}
          position={[8, 2, -6]}
          scale={[8, 5, 1]}
          rotation={[0, -Math.PI / 2, 0]}
          color="#FDE68A"
        />
      </Environment>

      <ambientLight intensity={Math.max(0.45, (spec.ambient_light_intensity || 0.85) * 0.65)} />
      <directionalLight position={[9, 12, 8]} intensity={1.7} castShadow />
      <directionalLight position={[-7, -3, -6]} intensity={0.65} color="#7DD3FC" />
      <hemisphereLight args={['#E2E8F0', '#0F172A', 0.45]} />

      <ContactShadows position={[0, -3.15, 0]} opacity={0.42} scale={18} blur={2.4} far={7} />
      <gridHelper args={[18, 18, '#1E293B', '#0F172A']} position={[0, -3.2, 0]} />

      <group>
        {spec.components.map((comp) => (
          <ProceduralPart
            key={comp.id}
            comp={comp}
            params={params}
            explodedFactor={explodedFactor}
            isPlaying={isPlaying}
            selected={selectedComponentId === comp.id}
            cutawayEnabled={cutawayEnabled}
            assemblyStage={assemblyStage}
            onSelect={() => onSelectComponent(comp.id)}
          />
        ))}
      </group>

      <OrbitControls
        ref={controlsRef as never}
        enableDamping
        dampingFactor={0.08}
        minDistance={2.0}
        maxDistance={26.0}
      />
    </>
  )
}

export function DynamicProceduralScene(props: DynamicProceduralSceneProps) {
  if (props.twoDFallback) {
    return (
      <div className="flex h-full min-h-[380px] flex-col justify-between rounded-[14px] border border-[var(--border-subtle)] bg-[#0B1220] p-5 text-slate-100">
        <div>
          <p className="text-xs font-semibold uppercase tracking-wider text-sky-400">
            2D Schematic Architecture View
          </p>
          <p className="mt-1 text-sm text-slate-300">{props.spec.fidelity_disclaimer}</p>
        </div>
        <div className="my-4 grid gap-2.5 sm:grid-cols-2 lg:grid-cols-3">
          {props.spec.components.map((c) => {
            const active = props.selectedComponentId === c.id
            return (
              <button
                key={c.id}
                type="button"
                onClick={() => props.onSelectComponent(c.id)}
                className={`rounded-[12px] border p-3 text-left transition ${
                  active
                    ? 'border-amber-400 bg-slate-800/90'
                    : 'border-slate-700 bg-slate-900/80 hover:border-slate-500'
                }`}
              >
                <div className="flex items-center gap-2">
                  <span className="h-3 w-3 rounded-full" style={{ backgroundColor: c.color }} />
                  <span className="text-xs font-semibold">{c.name}</span>
                </div>
                <p className="mt-1 text-[11px] text-slate-400">
                  {c.shape} · [{c.position.map((v) => v.toFixed(1)).join(', ')}]
                </p>
              </button>
            )
          })}
        </div>
      </div>
    )
  }

  const cam = props.spec.camera_position?.length === 3 ? props.spec.camera_position : [6.5, 4.0, 7.2]
  return (
    <Canvas
      shadows
      camera={{ position: cam as [number, number, number], fov: 44 }}
      dpr={[1, 2]}
      gl={{
        antialias: true,
        preserveDrawingBuffer: true,
        toneMapping: THREE.ACESFilmicToneMapping,
        toneMappingExposure: 1.15,
      }}
      className="h-full w-full rounded-[14px]"
    >
      <SceneInner {...props} />
    </Canvas>
  )
}
