import { fireEvent, render, screen } from '@testing-library/react'
import { describe, expect, it, vi } from 'vitest'
import { App } from '@/App'
import { CodeSandboxRunner } from '@/components/code/CodeSandboxRunner'
import { MathFormula, RichAcademicText } from '@/components/mathematics/MathRenderer'
import { computeLocalSimulation, LAB_SIMULATION_CATALOG } from '@/engines/simulation/simulationCatalog'
import { DynamicProceduralScene } from '@/engines/visualization/DynamicProceduralScene'
import { Lab2DFallback } from '@/engines/visualization/Lab2DFallback'

vi.stubGlobal(
  'fetch',
  vi.fn().mockImplementation(async (url: string) => {
    const path = String(url)
    if (path.includes('/tutor/status')) {
      return {
        ok: true,
        json: async () => ({
          success: true,
          data: {
            engine_ready: false,
            provider: 'gemini',
            model: 'gemini/gemini-3.5-flash-lite',
            provider_configured: false,
            missing_env_vars: ['GEMINI'],
            planned_nodes: ['classify_and_route'],
            notice: 'Configure an API key in Settings.',
          },
        }),
      }
    }
    if (path.includes('/tutor/providers')) {
      return {
        ok: true,
        json: async () => ({
          success: true,
          data: [
            {
              id: 'gemini',
              display_name: 'Google Gemini',
              configured: false,
              config_source: 'unconfigured',
              requires_api_key: true,
              models: [
                {
                  provider: 'gemini',
                  model: 'gemini/gemini-3.5-flash-lite',
                  display_name: 'Gemini 3.5 Flash Lite',
                  supports_streaming: true,
                  supports_tools: true,
                  context_window: 1000000,
                },
              ],
            },
          ],
        }),
      }
    }
    return {
      ok: true,
      json: async () => ({ success: true, data: [] }),
    }
  }),
)

describe('LEARNVERSE Foundation & Prompt 02 AI Tutor UI', () => {
  it('renders mathematical formulas with KaTeX', () => {
    const { container } = render(<MathFormula latex="E = mc^2" />)
    expect(container.querySelector('.katex')).toBeTruthy()
  })

  it('renders rich academic text with code blocks and math', () => {
    render(
      <RichAcademicText content={'Theorem $a^2+b^2=c^2$\n```python\nprint("ok")\n```'} />,
    )
    expect(screen.getByText('python')).toBeInTheDocument()
    expect(screen.getByText('print("ok")')).toBeInTheDocument()
  })

  it('mounts the unified navigation shell, navigates to AI Tutor, and switches tutor modes', async () => {
    render(<App />)
    expect(
      await screen.findByText(/Ask, build, or explore any topic/i, {}, { timeout: 5000 }),
    ).toBeInTheDocument()

    const tutorLink = screen.getByRole('link', { name: /AI Tutor/i })
    fireEvent.click(tutorLink)

    expect(
      await screen.findByRole('heading', { name: /AI Tutor Workspace/i }, { timeout: 5000 }),
    ).toBeInTheDocument()

    const socraticTab = await screen.findByRole('tab', { name: 'Socratic' })
    fireEvent.click(socraticTab)
    expect(socraticTab).toHaveAttribute('aria-selected', 'true')

    const mathTab = screen.getByRole('tab', { name: 'Math Tutor' })
    fireEvent.click(mathTab)
    expect(mathTab).toHaveAttribute('aria-selected', 'true')
  })

  it('computes deterministic physics, math, and CS simulations cleanly across 15 scenes', () => {
    expect(LAB_SIMULATION_CATALOG.length).toBeGreaterThanOrEqual(15)

    const proj = computeLocalSimulation('projectile-motion-lab', {
      velocity: 20,
      angle: 30,
      gravity: 10,
      height: 0,
    })
    const flight = proj.outputs.find((o) => o.label === 'Flight Time')
    expect(flight?.numeric).toBeCloseTo(2.0, 2)

    const bst = computeLocalSimulation('binary-search-tree-3d', { targetKey: 65, spread: 1 })
    expect(bst.outputs.find((o) => o.label === 'Visited Path')?.value).toContain('50 → 70 → 60 → 65')
  })

  it('renders the 2D schematic fallback safely when WebGL is toggled off', () => {
    render(
      <Lab2DFallback
        sceneSlug="electric-circuit-rc"
        params={{ voltage: 12, resistance: 120, capacitance: 4, elapsedTime: 0.5 }}
        reason="Test fallback"
      />,
    )
    expect(screen.getByText(/2D Schematic Fallback/i)).toBeInTheDocument()
    expect(screen.getByText(/Peak Current I₀/i)).toBeInTheDocument()
  })

  it('renders DynamicProceduralScene 2D schematic architecture and CodeSandboxRunner cleanly', () => {
    render(
      <DynamicProceduralScene
        spec={{
          visual_archetype: 'jet_engine',
          quality_tier: 'procedural_detailed_model',
          background_hex: '#0B1220',
          camera_position: [6, 4, 7],
          ambient_light_intensity: 0.8,
          axes_labels: ['X', 'Y', 'Z'],
          supports_exploded_view: true,
          supports_cutaway: true,
          components: [
            {
              id: 'intake_fan',
              name: 'Intake Fan Blades',
              role: 'compression',
              shape: 'radial_blades',
              subassembly: 'fan_stage',
              assembly_order: 1,
              position: [-2, 0, 0],
              rotation: [0, 0, 0],
              scale: [1, 1, 1],
              exploded_offset: [-1, 0, 0],
              separation_direction: [-1, 0, 0],
              separation_distance: 1,
              geometry_params: { blade_count: 16, hub_radius: 0.35, tip_radius: 1.2 },
              color: '#38BDF8',
              emissive_intensity: 0.2,
              opacity: 1,
              metalness: 0.85,
              roughness: 0.2,
              wireframe: false,
              animation: {},
              description: 'Draws ambient air into the bypass and core compressor.',
            },
          ],
          fidelity_disclaimer: 'Procedural CAD engineering 3D model.',
        }}
        params={{}}
        explodedFactor={0.5}
        cutawayEnabled
        assemblyStage={1}
        isPlaying={false}
        selectedComponentId="intake_fan"
        onSelectComponent={() => {}}
        resetSignal={0}
        twoDFallback
      />,
    )
    expect(screen.getByText(/Intake Fan Blades/i)).toBeInTheDocument()

    render(<CodeSandboxRunner initialCode={'print("sandbox ready")'} />)
    expect(screen.getByText(/Run Python/i)).toBeInTheDocument()
  })
})
