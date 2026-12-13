import * as React from 'react'
import {
  computeLocalSimulation,
  LAB_SIMULATIONS_BY_SLUG,
  type LabSceneSlug,
} from '@/engines/simulation/simulationCatalog'

interface Lab2DFallbackProps {
  sceneSlug: LabSceneSlug
  params: Record<string, number>
  reason?: string
}

export function Lab2DFallback({ sceneSlug, params, reason }: Lab2DFallbackProps) {
  const sim = LAB_SIMULATIONS_BY_SLUG[sceneSlug]
  const calc = React.useMemo(() => computeLocalSimulation(sceneSlug, params), [sceneSlug, params])

  // Render deterministic SVG curve or diagram representative of each simulation
  const points = React.useMemo(() => {
    const pts: string[] = []
    for (let i = 0; i <= 40; i++) {
      const u = i / 40
      const x = 30 + u * 340
      let y = 110
      if (sceneSlug === 'projectile-motion-lab') {
        const th = ((params.angle ?? 45) * Math.PI) / 180
        const v0 = params.velocity ?? 18
        const g = params.gravity ?? 9.81
        const tMax = Math.max(0.5, (2 * v0 * Math.sin(th)) / g)
        const t = u * tMax
        const h = (v0 * Math.sin(th) * t - 0.5 * g * t * t) / Math.max(1, (v0 * v0) / (2 * g))
        y = 175 - Math.max(0, h) * 125
      } else if (sceneSlug === 'harmonic-wave-surface' || sceneSlug === 'simple-harmonic-oscillator') {
        const k = params.frequency ?? params.stiffness ?? 2
        const amp = (params.amplitude ?? 0.8) * 52
        y = 110 - Math.sin(u * Math.PI * 2 * Math.max(1, k * 0.8)) * amp
      } else if (sceneSlug === 'electric-circuit-rc') {
        const tau = Math.max(0.05, (params.resistance ?? 120) * ((params.capacitance ?? 4) / 1000))
        const t = u * 3
        y = 175 - (1 - Math.exp(-t / tau)) * 125
      } else {
        const alpha = params.alpha ?? 0.4
        const nx = (u - 0.5) * 3
        y = 140 - alpha * nx * nx * 45
      }
      pts.push(`${x.toFixed(1)},${y.toFixed(1)}`)
    }
    return pts.join(' ')
  }, [sceneSlug, params])

  return (
    <div className="w-full h-full min-h-[380px] rounded-2xl bg-[#0a101d] text-slate-100 p-5 flex flex-col justify-between border border-white/10">
      <div className="flex items-center justify-between gap-2 text-xs">
        <span className="font-mono-code text-sky-400 uppercase tracking-wider">
          2D Schematic Fallback · {sim.domain}
        </span>
        {reason && <span className="text-slate-400">{reason}</span>}
      </div>

      <svg viewBox="0 0 400 210" className="w-full max-h-[250px] my-2">
        <line x1="25" y1="180" x2="380" y2="180" stroke="#334155" strokeWidth="1.5" />
        <line x1="25" y1="20" x2="25" y2="180" stroke="#334155" strokeWidth="1.5" />
        {sceneSlug === 'orbital-kepler-sandbox' || sceneSlug === 'solar-system-orrery' ? (
          <>
            <ellipse cx="200" cy="105" rx="120" ry="68" fill="none" stroke="#38bdf8" strokeWidth="2" />
            <circle cx="170" cy="105" r="14" fill="#f59e0b" />
            <circle cx="315" cy="95" r="8" fill="#22d3ee" />
          </>
        ) : (
          <polyline fill="none" stroke="#38bdf8" strokeWidth="3" points={points} />
        )}
      </svg>

      <div className="grid grid-cols-2 sm:grid-cols-4 gap-2 text-[11px]">
        {calc.outputs.slice(0, 4).map((o) => (
          <div key={o.label} className="p-2 rounded-lg bg-white/5 border border-white/10">
            <p className="text-slate-400 truncate">{o.label}</p>
            <p className="font-mono-code text-sky-300 font-semibold truncate">{o.value}</p>
          </div>
        ))}
      </div>
    </div>
  )
}
