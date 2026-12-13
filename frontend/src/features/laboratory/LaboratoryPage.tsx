import { useQuery, useQueryClient } from '@tanstack/react-query'
import {
  Box,
  Camera,
  Cpu,
  Download,
  Eye,
  Film,
  Layers,
  Loader2,
  Maximize2,
  MessageSquare,
  Minimize2,
  Pause,
  Play,
  RotateCcw,
  Save,
  Scissors,
  SlidersHorizontal,
  Sparkles,
  Trash2,
} from 'lucide-react'
import * as React from 'react'
import { useNavigate, useSearchParams } from 'react-router-dom'
import { RichAcademicText } from '@/components/mathematics/MathRenderer'
import { Badge, Button, Input, LinkButton, Surface } from '@/components/ui/primitives'
import { DynamicProceduralScene } from '@/engines/visualization/DynamicProceduralScene'
import { type LabSceneSlug, LabThreeEngine } from '@/engines/visualization/LabThreeEngine'
import { dynamicLabApi, laboratoryApi, libraryApi } from '@/services/learnverseApi'
import { useAppStore } from '@/stores/appStore'
import type {
  DynamicLabEvaluateResult,
  DynamicLabExperience,
  SimulationItem,
} from '@/types/api'

export function LaboratoryPage() {
  const user = useAppStore((s) => s.user)
  const activeSessionId = useAppStore((s) => s.activeSessionId)
  const [searchParams] = useSearchParams()
  const navigate = useNavigate()
  const queryClient = useQueryClient()

  const urlSceneId = searchParams.get('scene')
  const urlSessionId = searchParams.get('session') || activeSessionId
  const urlPrompt = searchParams.get('prompt') || ''

  const [promptInput, setPromptInput] = React.useState(urlPrompt)
  const [selectedSceneId, setSelectedSceneId] = React.useState<string | null>(urlSceneId)
  const [generating, setGenerating] = React.useState(false)
  const [genError, setGenError] = React.useState<string | null>(null)

  const [params, setParams] = React.useState<Record<string, number>>({})
  const [explodedFactor, setExplodedFactor] = React.useState(0)
  const [cutawayEnabled, setCutawayEnabled] = React.useState(false)
  const [assemblyStage, setAssemblyStage] = React.useState<number | null>(null)
  const [selectedComponentId, setSelectedComponentId] = React.useState<string | null>(null)
  const [isPlaying, setIsPlaying] = React.useState(true)
  const [twoDFallback, setTwoDFallback] = React.useState(false)
  const [resetSignal, setResetSignal] = React.useState(0)
  const [evalResult, setEvalResult] = React.useState<DynamicLabEvaluateResult | null>(null)
  const [saveNotice, setSaveNotice] = React.useState<string | null>(null)
  const [isFullscreen, setIsFullscreen] = React.useState(false)

  const [showFixtures, setShowFixtures] = React.useState(false)
  const [selectedFixtureSlug, setSelectedFixtureSlug] = React.useState<string | null>(null)

  const stageRef = React.useRef<HTMLDivElement>(null)
  const captureFnRef = React.useRef<(() => string | null) | null>(null)

  const scenesQuery = useQuery({
    queryKey: ['dynamic-lab-scenes', user?.id],
    queryFn: () => dynamicLabApi.list(),
    enabled: Boolean(user),
  })

  const fixturesQuery = useQuery({
    queryKey: ['reference-sim-fixtures'],
    queryFn: () => laboratoryApi.listSimulations(),
    enabled: showFixtures,
  })

  const scenes = React.useMemo(() => scenesQuery.data?.data ?? [], [scenesQuery.data?.data])
  const activeScene: DynamicLabExperience | null = React.useMemo(() => {
    if (selectedSceneId) {
      return scenes.find((s) => s.id === selectedSceneId) || scenes[0] || null
    }
    return scenes[0] || null
  }, [scenes, selectedSceneId])

  const initSceneRef = React.useRef<string | null>(null)
  React.useEffect(() => {
    if (urlSceneId && urlSceneId !== selectedSceneId) {
      setSelectedSceneId(urlSceneId)
    }
  }, [urlSceneId, selectedSceneId])

  React.useEffect(() => {
    if (!activeScene || initSceneRef.current === activeScene.id) return
    initSceneRef.current = activeScene.id
    const defaults: Record<string, number> = {}
    for (const p of activeScene.simulation_spec_json.parameters ?? []) {
      defaults[p.key] = Number(
        activeScene.saved_params_json?.parameters?.[p.key] ?? p.default_value,
      )
    }
    setParams(defaults)
    setExplodedFactor(Number(activeScene.saved_params_json?.exploded_factor ?? 0))
    setCutawayEnabled(Boolean(activeScene.saved_params_json?.cutaway_enabled ?? false))
    setAssemblyStage(
      typeof activeScene.saved_params_json?.assembly_stage === 'number'
        ? activeScene.saved_params_json.assembly_stage
        : null,
    )
    setSelectedComponentId(
      activeScene.saved_params_json?.selected_component_id ||
        activeScene.scene_spec_json.components?.[0]?.id ||
        null,
    )
    void dynamicLabApi
      .evaluate(activeScene.id, defaults)
      .then((res) => setEvalResult(res.data))
      .catch(() => {})
  }, [activeScene])

  const handleGenerate = async (e: React.FormEvent) => {
    e.preventDefault()
    if (!promptInput.trim() || generating || !user) return
    setGenerating(true)
    setGenError(null)
    setSelectedFixtureSlug(null)
    try {
      const res = await dynamicLabApi.generate({
        prompt: promptInput.trim(),
        session_id: urlSessionId || null,
      })
      setSelectedSceneId(res.data.id)
      void queryClient.invalidateQueries({ queryKey: ['dynamic-lab-scenes'] })
      void queryClient.invalidateQueries({ queryKey: ['library-items'] })
    } catch (err) {
      setGenError(err instanceof Error ? err.message : 'Failed to generate 3D Lab model.')
    } finally {
      setGenerating(false)
    }
  }

  const handleParamChange = (key: string, value: number) => {
    const next = { ...params, [key]: value }
    setParams(next)
    if (activeScene) {
      void dynamicLabApi
        .evaluate(activeScene.id, next)
        .then((res) => setEvalResult(res.data))
        .catch(() => {})
    }
  }

  const handleSaveState = async () => {
    if (!activeScene) return
    await dynamicLabApi.saveState(activeScene.id, {
      parameters: params,
      exploded_factor: explodedFactor,
      cutaway_enabled: cutawayEnabled,
      assembly_stage: assemblyStage,
      selected_component_id: selectedComponentId,
    })
    setSaveNotice('Parameters & view state saved.')
    setTimeout(() => setSaveNotice(null), 2500)
  }

  const handleDownloadGlb = async () => {
    if (!activeScene) return
    try {
      await dynamicLabApi.downloadGlb(activeScene.id, `${activeScene.topic || 'model'}.glb`)
      setSaveNotice('Exported 3D asset (.glb).')
      setTimeout(() => setSaveNotice(null), 2500)
    } catch (err) {
      setGenError(err instanceof Error ? err.message : 'Failed to download GLB asset.')
    }
  }

  const handleCapturePng = () => {
    const dataUrl = captureFnRef.current?.()
    if (!dataUrl || !activeScene) return
    const a = document.createElement('a')
    a.href = dataUrl
    a.download = `${(activeScene.topic || 'scene').replace(/\s+/g, '_')}_3d.png`
    document.body.appendChild(a)
    a.click()
    a.remove()
    setSaveNotice('Captured PNG viewport snapshot.')
    setTimeout(() => setSaveNotice(null), 2500)
  }

  const handleSaveNoteToLibrary = async () => {
    if (!activeScene) return
    await libraryApi.createItem({
      item_type: 'scene_3d',
      title: `3D Lab: ${activeScene.title}`,
      topic_label: activeScene.topic,
      summary: activeScene.explanations_json.overview || activeScene.prompt,
      session_id: activeScene.session_id || urlSessionId || null,
      reference_id: activeScene.id,
      reopen_route: `/lab?scene=${activeScene.id}`,
      tags: ['3d_lab', activeScene.domain],
    })
    setSaveNotice('Pinned snapshot to My Library.')
    void queryClient.invalidateQueries({ queryKey: ['library-items'] })
    setTimeout(() => setSaveNotice(null), 2500)
  }

  const handleDeleteScene = async (id: string) => {
    await dynamicLabApi.remove(id)
    if (selectedSceneId === id) setSelectedSceneId(null)
    void queryClient.invalidateQueries({ queryKey: ['dynamic-lab-scenes'] })
  }

  const selectedComponent = React.useMemo(() => {
    if (!activeScene) return null
    return (
      activeScene.scene_spec_json.components.find((c) => c.id === selectedComponentId) ||
      activeScene.scene_spec_json.components[0] ||
      null
    )
  }, [activeScene, selectedComponentId])

  const activeFixture: SimulationItem | null = React.useMemo(() => {
    if (!selectedFixtureSlug) return null
    return (fixturesQuery.data?.data ?? []).find((s) => s.slug === selectedFixtureSlug) || null
  }, [fixturesQuery.data, selectedFixtureSlug])

  const toggleFullscreen = () => {
    if (!stageRef.current) return
    if (!document.fullscreenElement) {
      void stageRef.current.requestFullscreen()
      setIsFullscreen(true)
    } else {
      void document.exitFullscreen()
      setIsFullscreen(false)
    }
  }

  return (
    <div className="mx-auto max-w-[1440px] space-y-5">
      {/* Top Prompt Builder */}
      <Surface className="space-y-3 p-5">
        <div className="flex flex-wrap items-center justify-between gap-2">
          <div className="flex items-center gap-2">
            <Cpu className="h-4 w-4 text-[var(--lv-accent)]" />
            <h1 className="font-display text-2xl text-[var(--lv-ink)]">
              Interactive 3D & Simulation Laboratory
            </h1>
          </div>
          <Badge tone="accent">Dynamic Procedural WebGL Engine</Badge>
        </div>

        {!user ? (
          <div className="flex items-center justify-between gap-3 rounded-xl bg-[var(--lv-surface-muted)] p-3.5">
            <p className="text-xs text-[var(--lv-ink-muted)]">
              Sign in to synthesize interactive 3D assemblies and mathematical simulations for any topic.
            </p>
            <LinkButton to="/auth" size="sm">
              Sign in / Register
            </LinkButton>
          </div>
        ) : (
          <form onSubmit={handleGenerate} className="flex flex-col gap-2 sm:flex-row">
            <Input
              value={promptInput}
              onChange={(e) => setPromptInput(e.target.value)}
              placeholder="Describe ANY 3D model or simulation to build (e.g. 'Create an interactive 3D jet engine', 'Visualize Fourier transform with adjustable frequency', 'Human heart valves', 'Black hole accretion disk')..."
              className="flex-1"
            />
            <Button type="submit" disabled={generating || promptInput.trim().length < 3}>
              {generating ? (
                <>
                  <Loader2 className="h-4 w-4 animate-spin" />
                  Building 3D Lab…
                </>
              ) : (
                <>
                  <Sparkles className="h-4 w-4" />
                  Generate 3D Scene
                </>
              )}
            </Button>
          </form>
        )}

        {genError && <p className="text-xs text-[var(--lv-danger)]">{genError}</p>}
      </Surface>

      <div className="grid gap-5 lg:grid-cols-[290px_minmax(0,1fr)]">
        {/* Sidebar: User Generated 3D Scenes */}
        <aside className="space-y-4">
          <Surface className="space-y-3 p-4">
            <div className="flex items-center justify-between">
              <span className="text-xs font-semibold uppercase tracking-wider text-[var(--lv-ink-subtle)]">
                Your Generated Labs ({scenes.length})
              </span>
            </div>

            {scenes.length === 0 ? (
              <p className="text-xs text-[var(--lv-ink-muted)]">
                No custom 3D labs generated yet. Enter any model or physical phenomenon above to synthesize one.
              </p>
            ) : (
              <div className="space-y-2">
                {scenes.map((sc) => {
                  const active = activeScene?.id === sc.id && !selectedFixtureSlug
                  return (
                    <div
                      key={sc.id}
                      className={`group flex items-start justify-between gap-2 rounded-xl border p-2.5 text-left transition ${
                        active
                          ? 'border-[var(--lv-accent)] bg-[var(--lv-accent-soft)]'
                          : 'border-[var(--lv-border)] hover:bg-[var(--lv-surface-muted)]'
                      }`}
                    >
                      <button
                        type="button"
                        onClick={() => {
                          setSelectedFixtureSlug(null)
                          setSelectedSceneId(sc.id)
                        }}
                        className="flex-1 text-left cursor-pointer"
                      >
                        <p className="line-clamp-1 text-xs font-semibold text-[var(--lv-ink)]">
                          {sc.title}
                        </p>
                        <p className="mt-0.5 text-[11px] text-[var(--lv-ink-subtle)]">
                          {sc.domain} · {sc.scene_spec_json.components?.length || 0} parts
                        </p>
                      </button>
                      <button
                        type="button"
                        onClick={() => void handleDeleteScene(sc.id)}
                        className="rounded p-1 text-[var(--lv-ink-subtle)] opacity-70 hover:text-[var(--lv-danger)] group-hover:opacity-100 cursor-pointer"
                        title="Delete 3D scene"
                      >
                        <Trash2 className="h-3.5 w-3.5" />
                      </button>
                    </div>
                  )
                })}
              </div>
            )}
          </Surface>

          {/* Secondary collapsed reference fixtures */}
          <Surface className="p-3.5">
            <details
              open={showFixtures}
              onToggle={(e) => setShowFixtures((e.target as HTMLDetailsElement).open)}
            >
              <summary className="cursor-pointer text-xs font-medium text-[var(--lv-ink-subtle)]">
                Optional Reference Examples
              </summary>
              <div className="mt-2 space-y-1">
                {(fixturesQuery.data?.data ?? []).map((sim) => (
                  <button
                    key={sim.id}
                    type="button"
                    onClick={() => setSelectedFixtureSlug(sim.slug)}
                    className={`block w-full rounded px-2 py-1 text-left text-xs cursor-pointer ${
                      selectedFixtureSlug === sim.slug
                        ? 'bg-[var(--lv-accent-soft)] font-medium text-[var(--lv-accent)]'
                        : 'text-[var(--lv-ink-muted)] hover:bg-[var(--lv-surface-muted)]'
                    }`}
                  >
                    {sim.title}
                  </button>
                ))}
              </div>
            </details>
          </Surface>
        </aside>

        {/* Main Viewport & Inspectors */}
        <div className="space-y-4">
          {selectedFixtureSlug && activeFixture ? (
            <Surface className="space-y-4 p-5">
              <div className="flex items-center justify-between">
                <div>
                  <Badge tone="neutral">Reference Example</Badge>
                  <h2 className="mt-1 font-display text-xl">{activeFixture.title}</h2>
                </div>
                <Button size="sm" variant="secondary" onClick={() => setSelectedFixtureSlug(null)}>
                  Back to Dynamic Labs
                </Button>
              </div>
              <div className="h-[420px] overflow-hidden rounded-2xl">
                <LabThreeEngine
                  sceneSlug={activeFixture.slug as LabSceneSlug}
                  params={activeFixture.default_state as Record<string, number>}
                  paused={!isPlaying}
                  force2DFallback={twoDFallback}
                  resetCameraNonce={resetSignal}
                  selectedId={null}
                  onSelectObject={() => {}}
                />
              </div>
            </Surface>
          ) : !activeScene ? (
            <Surface className="flex min-h-[420px] flex-col items-center justify-center gap-3 p-8 text-center">
              <Box className="h-10 w-10 text-[var(--lv-ink-subtle)]" />
              <h2 className="font-display text-2xl text-[var(--lv-ink)]">
                Interactive 3D & Scientific Simulation Stage
              </h2>
              <p className="max-w-md text-xs text-[var(--lv-ink-muted)]">
                Generate a 3D model or parametric simulation for any topic using the prompt bar above—from
                a turbofan jet engine or black hole accretion disk to Fourier harmonic waves or cellular mechanisms.
              </p>
            </Surface>
          ) : (
            <>
              <div ref={stageRef}>
                <Surface className="space-y-3 p-4">
                  <div className="flex flex-wrap items-center justify-between gap-2">
                    <div>
                      <div className="flex flex-wrap items-center gap-1.5">
                        <Badge tone="accent">{activeScene.domain}</Badge>
                        <Badge tone="neutral">{activeScene.learner_level}</Badge>
                        <Badge tone="success">
                          {activeScene.scene_spec_json.components.length} interactive parts
                        </Badge>
                        <Badge tone="neutral">
                          {activeScene.quality_tier === 'parametric_visualization'
                            ? 'Parametric Math GLB'
                            : 'Detailed CAD/Procedural GLB'}
                        </Badge>
                        {typeof activeScene.scene_spec_json.mesh_stats?.total_vertices === 'number' && (
                          <Badge tone="neutral">
                            {Number(activeScene.scene_spec_json.mesh_stats.total_vertices).toLocaleString()} verts
                          </Badge>
                        )}
                      </div>
                      <h2 className="mt-1 font-display text-2xl text-[var(--lv-ink)]">
                        {activeScene.title}
                      </h2>
                    </div>

                    <div className="flex flex-wrap items-center gap-1.5">
                      <Button
                        size="sm"
                        variant={cutawayEnabled ? 'primary' : 'secondary'}
                        onClick={() => setCutawayEnabled((v) => !v)}
                        title="Toggle cutaway casing cross-section"
                      >
                        <Scissors className="h-3.5 w-3.5" />
                        {cutawayEnabled ? 'Cutaway On' : 'Cutaway'}
                      </Button>
                      <Button
                        size="sm"
                        variant="secondary"
                        onClick={() => setIsPlaying((p) => !p)}
                      >
                        {isPlaying ? <Pause className="h-3.5 w-3.5" /> : <Play className="h-3.5 w-3.5" />}
                        {isPlaying ? 'Pause' : 'Play'}
                      </Button>
                      <Button
                        size="sm"
                        variant="secondary"
                        onClick={() => setTwoDFallback((v) => !v)}
                      >
                        <Eye className="h-3.5 w-3.5" />
                        {twoDFallback ? '3D View' : '2D Map'}
                      </Button>
                      {!twoDFallback && (
                        <Button
                          size="sm"
                          variant="secondary"
                          onClick={handleCapturePng}
                          title="Capture PNG screenshot"
                        >
                          <Camera className="h-3.5 w-3.5" />
                        </Button>
                      )}
                      <Button
                        size="sm"
                        variant="secondary"
                        onClick={() => void handleDownloadGlb()}
                        title="Download multi-mesh glTF binary (.glb)"
                      >
                        <Download className="h-3.5 w-3.5" /> GLB
                      </Button>
                      <Button
                        size="sm"
                        variant="secondary"
                        onClick={() => setResetSignal((n) => n + 1)}
                      >
                        <RotateCcw className="h-3.5 w-3.5" />
                      </Button>
                      <Button size="sm" variant="secondary" onClick={toggleFullscreen}>
                        {isFullscreen ? (
                          <Minimize2 className="h-3.5 w-3.5" />
                        ) : (
                          <Maximize2 className="h-3.5 w-3.5" />
                        )}
                      </Button>
                    </div>
                  </div>

                  {/* 3D Procedural Viewport */}
                  <div className="h-[440px] w-full overflow-hidden rounded-2xl border border-[var(--lv-border)]">
                    <DynamicProceduralScene
                      spec={activeScene.scene_spec_json}
                      params={params}
                      explodedFactor={explodedFactor}
                      cutawayEnabled={cutawayEnabled}
                      assemblyStage={assemblyStage}
                      isPlaying={isPlaying}
                      selectedComponentId={selectedComponentId}
                      onSelectComponent={setSelectedComponentId}
                      resetSignal={resetSignal}
                      twoDFallback={twoDFallback}
                      onCaptureReady={(fn) => {
                        captureFnRef.current = fn
                      }}
                    />
                  </div>

                  {/* Exploded View, Assembly Stage Scrubber + Actions Bar */}
                  <div className="flex flex-wrap items-center justify-between gap-3 rounded-xl bg-[var(--lv-surface-muted)] px-3.5 py-2.5">
                    <div className="flex flex-wrap items-center gap-4">
                      <div className="flex items-center gap-2.5">
                        <Layers className="h-4 w-4 text-[var(--lv-accent)]" />
                        <label className="text-xs font-medium text-[var(--lv-ink-muted)]">
                          Exploded ({explodedFactor.toFixed(1)}×)
                        </label>
                        <input
                          type="range"
                          min={0}
                          max={1.8}
                          step={0.1}
                          value={explodedFactor}
                          onChange={(e) => setExplodedFactor(parseFloat(e.target.value))}
                          className="w-28 accent-[var(--lv-accent)]"
                        />
                      </div>
                      {(() => {
                        const maxStage = Math.max(
                          1,
                          ...activeScene.scene_spec_json.components.map((c) => c.assembly_order ?? 1),
                        )
                        if (maxStage <= 1) return null
                        return (
                          <div className="flex items-center gap-2">
                            <label className="text-xs font-medium text-[var(--lv-ink-muted)]">
                              Stage ({assemblyStage === null ? 'All' : `${assemblyStage}/${maxStage}`})
                            </label>
                            <input
                              type="range"
                              min={1}
                              max={maxStage + 1}
                              step={1}
                              value={assemblyStage ?? maxStage + 1}
                              onChange={(e) => {
                                const v = Number(e.target.value)
                                setAssemblyStage(v > maxStage ? null : v)
                              }}
                              className="w-24 accent-[var(--lv-accent)]"
                            />
                          </div>
                        )
                      })()}
                    </div>
                    <div className="flex flex-wrap items-center gap-2">
                      <Button size="sm" variant="secondary" onClick={() => void handleSaveState()}>
                        <Save className="h-3.5 w-3.5" /> Save State
                      </Button>
                      <Button
                        size="sm"
                        variant="secondary"
                        onClick={() => void handleSaveNoteToLibrary()}
                      >
                        Save to Library
                      </Button>
                      <Button
                        size="sm"
                        variant="secondary"
                        onClick={() =>
                          navigate(
                            `/tutor?prompt=${encodeURIComponent(
                              `Explain the role of '${selectedComponent?.name || activeScene.title}' in ${activeScene.topic}`,
                            )}${activeScene.session_id ? `&session=${activeScene.session_id}` : ''}`,
                          )
                        }
                      >
                        <MessageSquare className="h-3.5 w-3.5" /> Ask Tutor
                      </Button>
                      <Button
                        size="sm"
                        variant="ghost"
                        onClick={() =>
                          navigate(
                            `/video-studio?topic=${encodeURIComponent(activeScene.title)}&scene=${activeScene.id}${
                              activeScene.asset_id ? `&asset=${activeScene.asset_id}` : ''
                            }`,
                          )
                        }
                      >
                        <Film className="h-3.5 w-3.5" /> Create Video
                      </Button>
                    </div>
                  </div>

                  {saveNotice && (
                    <p className="text-xs font-medium text-[var(--lv-success)]">{saveNotice}</p>
                  )}

                  <p className="text-[11px] text-[var(--lv-ink-subtle)]">
                    {activeScene.scene_spec_json.fidelity_disclaimer}
                  </p>
                </Surface>
              </div>

              {/* Component Inspector + Interactive Sliders */}
              <div className="grid gap-4 md:grid-cols-2">
                <Surface className="space-y-3 p-4">
                  <div className="flex items-center justify-between">
                    <h3 className="font-display text-lg text-[var(--lv-ink)]">
                      Component Inspector
                    </h3>
                    <span className="text-xs text-[var(--lv-ink-subtle)]">
                      Click any 3D part or chip
                    </span>
                  </div>

                  <div className="flex flex-wrap gap-1.5">
                    {activeScene.scene_spec_json.components.map((comp) => {
                      const active = selectedComponent?.id === comp.id
                      return (
                        <button
                          key={comp.id}
                          type="button"
                          onClick={() => setSelectedComponentId(comp.id)}
                          className={`flex items-center gap-1.5 rounded-full border px-2.5 py-1 text-xs transition cursor-pointer ${
                            active
                              ? 'border-[var(--lv-accent)] bg-[var(--lv-accent-soft)] font-semibold text-[var(--lv-accent)]'
                              : 'border-[var(--lv-border)] text-[var(--lv-ink-muted)]'
                          }`}
                        >
                          <span
                            className="h-2.5 w-2.5 rounded-full"
                            style={{ backgroundColor: comp.color }}
                          />
                          {comp.name}
                        </button>
                      )
                    })}
                  </div>

                  {selectedComponent && (
                    <div className="space-y-2 rounded-xl bg-[var(--lv-surface-muted)] p-3.5">
                      <div className="flex items-center justify-between">
                        <span className="text-sm font-semibold text-[var(--lv-ink)]">
                          {selectedComponent.name}
                        </span>
                        <Badge tone="neutral">{selectedComponent.role}</Badge>
                      </div>
                      <p className="text-xs leading-relaxed text-[var(--lv-ink-muted)]">
                        {selectedComponent.description}
                      </p>
                      {selectedComponent.key_equation && (
                        <div className="rounded bg-[var(--lv-surface)] p-2 font-mono text-xs text-[var(--lv-accent)]">
                          {selectedComponent.key_equation}
                        </div>
                      )}
                    </div>
                  )}
                </Surface>

                {/* Live Parameter Controls & Telemetry Readouts */}
                <Surface className="space-y-3 p-4">
                  <div className="flex items-center gap-2">
                    <SlidersHorizontal className="h-4 w-4 text-[var(--lv-accent)]" />
                    <h3 className="font-display text-lg text-[var(--lv-ink)]">
                      Interactive Parameters & Telemetry
                    </h3>
                  </div>

                  <div className="space-y-3">
                    {activeScene.simulation_spec_json.parameters.map((p) => {
                      const cur = params[p.key] ?? p.default_value
                      return (
                        <div key={p.key} className="space-y-1">
                          <div className="flex items-center justify-between text-xs">
                            <span className="font-medium text-[var(--lv-ink)]">{p.label}</span>
                            <span className="font-mono text-[var(--lv-accent)]">
                              {cur} {p.unit}
                            </span>
                          </div>
                          <input
                            type="range"
                            min={p.min_value}
                            max={p.max_value}
                            step={p.step}
                            value={cur}
                            onChange={(e) => handleParamChange(p.key, parseFloat(e.target.value))}
                            className="w-full accent-[var(--lv-accent)]"
                          />
                        </div>
                      )
                    })}
                  </div>

                  {evalResult && Object.keys(evalResult.computed_outputs).length > 0 && (
                    <div className="grid grid-cols-2 gap-2 pt-2">
                      {Object.entries(evalResult.computed_outputs).map(([k, out]) => (
                        <div
                          key={k}
                          className="rounded-xl border border-[var(--lv-border)] bg-[var(--lv-surface-muted)] p-2.5"
                        >
                          <p className="text-[11px] text-[var(--lv-ink-subtle)]">{out.label}</p>
                          <p className="mt-0.5 font-mono text-sm font-semibold text-[var(--lv-ink)]">
                            {out.value !== null ? out.value : '—'} {out.unit}
                          </p>
                        </div>
                      ))}
                    </div>
                  )}
                </Surface>
              </div>

              {/* Mathematical Curve Plot + Conceptual Deep Dive */}
              <Surface className="space-y-4 p-5">
                {evalResult && evalResult.chart_series.length > 1 && (
                  <div className="space-y-1.5">
                    <p className="text-xs font-semibold uppercase tracking-wider text-[var(--lv-ink-subtle)]">
                      Live Parametric Response ({activeScene.simulation_spec_json.chart_y_label} vs{' '}
                      {activeScene.simulation_spec_json.chart_x_label})
                    </p>
                    <LiveSeriesSvg series={evalResult.chart_series} />
                  </div>
                )}

                <div className="grid gap-4 md:grid-cols-2">
                  <div className="space-y-2">
                    <h4 className="font-display text-base text-[var(--lv-ink)]">
                      How It Works & Physical Intuition
                    </h4>
                    <p className="text-xs leading-relaxed text-[var(--lv-ink-muted)]">
                      {activeScene.explanations_json.overview}
                    </p>
                    {activeScene.explanations_json.intuition && (
                      <p className="text-xs leading-relaxed text-[var(--lv-ink-muted)]">
                        {activeScene.explanations_json.intuition}
                      </p>
                    )}
                  </div>
                  <div className="space-y-2">
                    <h4 className="font-display text-base text-[var(--lv-ink)]">
                      Governing Equations & Applications
                    </h4>
                    {activeScene.simulation_spec_json.equations.map((eq, idx) => (
                      <div key={idx} className="rounded bg-[var(--lv-surface-muted)] px-3 py-2 text-xs">
                        <RichAcademicText content={`$$${eq.replaceAll('$$', '')}$$`} />
                      </div>
                    ))}
                    {(activeScene.explanations_json.real_world_applications ?? []).length > 0 && (
                      <ul className="list-disc space-y-0.5 pl-4 text-xs text-[var(--lv-ink-muted)]">
                        {(activeScene.explanations_json.real_world_applications ?? []).map((app, i) => (
                          <li key={i}>{app}</li>
                        ))}
                      </ul>
                    )}
                  </div>
                </div>
              </Surface>
            </>
          )}
        </div>
      </div>
    </div>
  )
}

function LiveSeriesSvg({ series }: { series: Array<{ x: number; y: number }> }) {
  const xs = series.map((p) => p.x)
  const ys = series.map((p) => p.y)
  const minX = Math.min(...xs)
  const maxX = Math.max(...xs) || 1
  const minY = Math.min(...ys)
  const maxY = Math.max(...ys)
  const spanY = Math.max(0.001, maxY - minY)

  const path = series
    .map((pt, i) => {
      const px = 20 + ((pt.x - minX) / Math.max(0.001, maxX - minX)) * 560
      const py = 120 - ((pt.y - minY) / spanY) * 95
      return `${i === 0 ? 'M' : 'L'}${px.toFixed(1)},${py.toFixed(1)}`
    })
    .join(' ')

  return (
    <svg viewBox="0 0 600 135" className="h-32 w-full rounded-xl bg-[#0B1220]">
      <line x1="20" y1="72" x2="580" y2="72" stroke="#1E293B" strokeDasharray="4 4" />
      <path d={path} fill="none" stroke="#38BDF8" strokeWidth="2.5" />
    </svg>
  )
}
