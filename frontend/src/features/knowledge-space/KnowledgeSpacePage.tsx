import { useQuery, useQueryClient } from '@tanstack/react-query'
import {
  Box,
  Expand,
  GraduationCap,
  HelpCircle,
  Loader2,
  Network,
  Sparkles,
  Trash2,
} from 'lucide-react'
import * as React from 'react'
import { useNavigate, useSearchParams } from 'react-router-dom'
import { RichAcademicText } from '@/components/mathematics/MathRenderer'
import { Badge, Button, Input, LinkButton, Surface } from '@/components/ui/primitives'
import { dynamicKnowledgeApi } from '@/services/learnverseApi'
import { useAppStore } from '@/stores/appStore'
import type { DynamicKnowledgeGraph, DynamicKnowledgeNode } from '@/types/api'

const CATEGORY_COLORS: Record<string, string> = {
  core: '#2563EB',
  prerequisite: '#059669',
  mechanism: '#7C3AED',
  equation: '#D97706',
  application: '#0284C7',
  pitfall: '#DC2626',
  concept: '#2563EB',
}

export function KnowledgeSpacePage() {
  const user = useAppStore((s) => s.user)
  const activeSessionId = useAppStore((s) => s.activeSessionId)
  const activeTopic = useAppStore((s) => s.activeTopic)
  const [searchParams] = useSearchParams()
  const navigate = useNavigate()
  const queryClient = useQueryClient()

  const urlGraphId = searchParams.get('graph')
  const urlSessionId = searchParams.get('session') || activeSessionId
  const urlTopic = searchParams.get('topic') || activeTopic || ''

  const [topicInput, setTopicInput] = React.useState(urlTopic)
  const [selectedGraphId, setSelectedGraphId] = React.useState<string | null>(urlGraphId)
  const [selectedNodeId, setSelectedNodeId] = React.useState<string | null>(null)
  const [generating, setGenerating] = React.useState(false)
  const [expanding, setExpanding] = React.useState(false)
  const [error, setError] = React.useState<string | null>(null)

  const graphsQuery = useQuery({
    queryKey: ['dynamic-knowledge-graphs', user?.id],
    queryFn: () => dynamicKnowledgeApi.list(),
    enabled: Boolean(user),
  })

  const graphs = React.useMemo(() => graphsQuery.data?.data ?? [], [graphsQuery.data?.data])
  const activeGraph: DynamicKnowledgeGraph | null = React.useMemo(() => {
    if (selectedGraphId) {
      return graphs.find((g) => g.id === selectedGraphId) || graphs[0] || null
    }
    return graphs[0] || null
  }, [graphs, selectedGraphId])

  const initGraphRef = React.useRef<string | null>(null)
  React.useEffect(() => {
    if (urlGraphId && urlGraphId !== selectedGraphId) {
      setSelectedGraphId(urlGraphId)
    }
  }, [urlGraphId, selectedGraphId])

  React.useEffect(() => {
    if (!activeGraph || initGraphRef.current === activeGraph.id) return
    initGraphRef.current = activeGraph.id
    if (activeGraph.nodes_json.length > 0) {
      setSelectedNodeId((prev) =>
        prev && activeGraph.nodes_json.some((n) => n.id === prev)
          ? prev
          : activeGraph.nodes_json[0].id,
      )
    }
  }, [activeGraph])

  const selectedNode: DynamicKnowledgeNode | null = React.useMemo(() => {
    if (!activeGraph) return null
    return (
      activeGraph.nodes_json.find((n) => n.id === selectedNodeId) ||
      activeGraph.nodes_json[0] ||
      null
    )
  }, [activeGraph, selectedNodeId])

  const handleGenerate = async (e: React.FormEvent) => {
    e.preventDefault()
    if (!topicInput.trim() || generating || !user) return
    setGenerating(true)
    setError(null)
    try {
      const res = await dynamicKnowledgeApi.generate({
        topic: topicInput.trim(),
        session_id: urlSessionId || null,
      })
      setSelectedGraphId(res.data.id)
      setSelectedNodeId(res.data.nodes_json[0]?.id || null)
      void queryClient.invalidateQueries({ queryKey: ['dynamic-knowledge-graphs'] })
    } catch (err) {
      setError(err instanceof Error ? err.message : 'Unable to generate concept knowledge graph.')
    } finally {
      setGenerating(false)
    }
  }

  const handleExpandNode = async (nodeId: string) => {
    if (!activeGraph || expanding) return
    setExpanding(true)
    setError(null)
    try {
      await dynamicKnowledgeApi.expand(activeGraph.id, nodeId)
      void queryClient.invalidateQueries({ queryKey: ['dynamic-knowledge-graphs'] })
    } catch (err) {
      setError(err instanceof Error ? err.message : 'Unable to expand concept node.')
    } finally {
      setExpanding(false)
    }
  }

  const handleDelete = async (id: string) => {
    await dynamicKnowledgeApi.remove(id)
    if (selectedGraphId === id) setSelectedGraphId(null)
    void queryClient.invalidateQueries({ queryKey: ['dynamic-knowledge-graphs'] })
  }

  const nodeLookup = React.useMemo(() => {
    const map = new Map<string, DynamicKnowledgeNode>()
    for (const n of activeGraph?.nodes_json ?? []) {
      map.set(n.id, n)
    }
    return map
  }, [activeGraph])

  return (
    <div className="mx-auto max-w-[1440px] space-y-5">
      {/* Dynamic Concept Graph Generator */}
      <Surface className="space-y-3 p-5">
        <div className="flex flex-wrap items-center justify-between gap-2">
          <div className="flex items-center gap-2">
            <Network className="h-4 w-4 text-[var(--lv-accent)]" />
            <h1 className="font-display text-2xl text-[var(--lv-ink)]">
              Dynamic Knowledge Space
            </h1>
          </div>
          <Badge tone="accent">Interactive Expandable Concept Maps</Badge>
        </div>

        {!user ? (
          <div className="flex items-center justify-between gap-3 rounded-xl bg-[var(--lv-surface-muted)] p-3.5">
            <p className="text-xs text-[var(--lv-ink-muted)]">
              Sign in to generate interactive, expandable concept graphs for any subject or domain.
            </p>
            <LinkButton to="/auth" size="sm">
              Sign in / Register
            </LinkButton>
          </div>
        ) : (
          <form onSubmit={handleGenerate} className="flex flex-col gap-2 sm:flex-row">
            <Input
              value={topicInput}
              onChange={(e) => setTopicInput(e.target.value)}
              placeholder="Generate a concept map for ANY topic (e.g. 'General Relativity & Black Holes', 'Jet Propulsion Cycles', 'Python Decorators & Closures', 'Fourier Analysis')..."
              className="flex-1"
            />
            <Button type="submit" disabled={generating || topicInput.trim().length < 2}>
              {generating ? (
                <>
                  <Loader2 className="h-4 w-4 animate-spin" />
                  Mapping Concepts…
                </>
              ) : (
                <>
                  <Sparkles className="h-4 w-4" />
                  Generate Concept Map
                </>
              )}
            </Button>
          </form>
        )}

        {error && <p className="text-xs text-[var(--lv-danger)]">{error}</p>}
      </Surface>

      <div className="grid gap-5 lg:grid-cols-[260px_minmax(0,1fr)_340px]">
        {/* Saved User Graphs */}
        <Surface className="space-y-3 p-4">
          <p className="text-xs font-semibold uppercase tracking-wider text-[var(--lv-ink-subtle)]">
            Your Concept Maps ({graphs.length})
          </p>
          {graphs.length === 0 ? (
            <p className="text-xs text-[var(--lv-ink-muted)]">
              No concept maps generated yet. Enter any topic above to construct your first interactive map.
            </p>
          ) : (
            <div className="space-y-2">
              {graphs.map((g) => (
                <div
                  key={g.id}
                  className={`flex items-start justify-between gap-2 rounded-xl border p-2.5 ${
                    activeGraph?.id === g.id
                      ? 'border-[var(--lv-accent)] bg-[var(--lv-accent-soft)]'
                      : 'border-[var(--lv-border)] hover:bg-[var(--lv-surface-muted)]'
                  }`}
                >
                  <button
                    type="button"
                    onClick={() => setSelectedGraphId(g.id)}
                    className="flex-1 text-left cursor-pointer"
                  >
                    <p className="line-clamp-1 text-xs font-semibold text-[var(--lv-ink)]">
                      {g.title}
                    </p>
                    <p className="mt-0.5 text-[11px] text-[var(--lv-ink-subtle)]">
                      {g.nodes_json.length} concepts · {g.edges_json.length} links
                    </p>
                  </button>
                  <button
                    type="button"
                    onClick={() => void handleDelete(g.id)}
                    className="p-1 text-[var(--lv-ink-subtle)] hover:text-[var(--lv-danger)] cursor-pointer"
                  >
                    <Trash2 className="h-3.5 w-3.5" />
                  </button>
                </div>
              ))}
            </div>
          )}
        </Surface>

        {/* Interactive Graph Canvas */}
        <Surface className="space-y-3 p-4">
          {!activeGraph ? (
            <div className="flex min-h-[460px] flex-col items-center justify-center gap-3 text-center">
              <Network className="h-10 w-10 text-[var(--lv-ink-subtle)]" />
              <h2 className="font-display text-xl text-[var(--lv-ink)]">
                Your Knowledge Space Is Ready to Grow
              </h2>
              <p className="max-w-md text-xs text-[var(--lv-ink-muted)]">
                Unlike static textbook hierarchies, every concept map here is built dynamically around your
                questions and expandable to arbitrary depth.
              </p>
            </div>
          ) : (
            <>
              <div>
                <h2 className="font-display text-xl text-[var(--lv-ink)]">{activeGraph.title}</h2>
                <p className="text-xs text-[var(--lv-ink-muted)]">{activeGraph.summary}</p>
              </div>

              <div className="overflow-hidden rounded-2xl border border-[var(--lv-border)] bg-[#0B1220]">
                <svg viewBox="0 0 900 520" className="h-[460px] w-full">
                  {activeGraph.edges_json.map((edge) => {
                    const src = nodeLookup.get(edge.source)
                    const tgt = nodeLookup.get(edge.target)
                    if (!src || !tgt) return null
                    const midX = (src.x + tgt.x) / 2
                    const midY = (src.y + tgt.y) / 2
                    return (
                      <g key={edge.id}>
                        <line
                          x1={src.x}
                          y1={src.y}
                          x2={tgt.x}
                          y2={tgt.y}
                          stroke="#334155"
                          strokeWidth="1.8"
                        />
                        <text
                          x={midX}
                          y={midY - 4}
                          textAnchor="middle"
                          fill="#64748B"
                          fontSize="9"
                        >
                          {edge.relationship}
                        </text>
                      </g>
                    )
                  })}

                  {activeGraph.nodes_json.map((node) => {
                    const selected = selectedNode?.id === node.id
                    const color = CATEGORY_COLORS[node.category] || '#2563EB'
                    return (
                      <g
                        key={node.id}
                        transform={`translate(${node.x}, ${node.y})`}
                        onClick={() => setSelectedNodeId(node.id)}
                        className="cursor-pointer"
                      >
                        <rect
                          x={-72}
                          y={-22}
                          width={144}
                          height={44}
                          rx={12}
                          fill={selected ? '#1E293B' : '#0F172A'}
                          stroke={selected ? '#FACC15' : color}
                          strokeWidth={selected ? 2.8 : 1.8}
                        />
                        <circle cx={-56} cy={0} r={5} fill={color} />
                        <text
                          x={6}
                          y={4}
                          textAnchor="middle"
                          fill="#F8FAFC"
                          fontSize="11"
                          fontWeight={selected ? 700 : 500}
                        >
                          {node.label.length > 18 ? `${node.label.slice(0, 17)}…` : node.label}
                        </text>
                      </g>
                    )
                  })}
                </svg>
              </div>
            </>
          )}
        </Surface>

        {/* Concept Node Inspector */}
        <Surface className="space-y-3 p-4">
          {!selectedNode ? (
            <p className="text-xs text-[var(--lv-ink-muted)]">
              Select any concept node on the map to read definitions, equations, examples, or expand sub-branches.
            </p>
          ) : (
            <>
              <div className="flex items-start justify-between gap-2">
                <div>
                  <Badge tone="accent">{selectedNode.category}</Badge>
                  <h3 className="mt-1 font-display text-xl text-[var(--lv-ink)]">
                    {selectedNode.label}
                  </h3>
                </div>
                <Button
                  size="sm"
                  variant="secondary"
                  disabled={expanding}
                  onClick={() => void handleExpandNode(selectedNode.id)}
                >
                  {expanding ? (
                    <Loader2 className="h-3.5 w-3.5 animate-spin" />
                  ) : (
                    <Expand className="h-3.5 w-3.5" />
                  )}
                  Expand
                </Button>
              </div>

              <div className="text-xs leading-relaxed text-[var(--lv-ink-muted)]">
                <RichAcademicText content={selectedNode.summary} />
              </div>

              {selectedNode.equations.length > 0 && (
                <div className="space-y-1">
                  <p className="text-[11px] font-semibold uppercase tracking-wider text-[var(--lv-ink-subtle)]">
                    Equations / Rules
                  </p>
                  {selectedNode.equations.map((eq, i) => (
                    <div key={i} className="rounded bg-[var(--lv-surface-muted)] p-2 font-mono text-xs">
                      {eq}
                    </div>
                  ))}
                </div>
              )}

              {selectedNode.examples.length > 0 && (
                <div className="space-y-1">
                  <p className="text-[11px] font-semibold uppercase tracking-wider text-[var(--lv-ink-subtle)]">
                    Examples
                  </p>
                  <ul className="list-disc space-y-1 pl-4 text-xs text-[var(--lv-ink-muted)]">
                    {selectedNode.examples.map((ex, i) => (
                      <li key={i}>{ex}</li>
                    ))}
                  </ul>
                </div>
              )}

              {selectedNode.follow_ups.length > 0 && (
                <div className="space-y-1">
                  <p className="text-[11px] font-semibold uppercase tracking-wider text-[var(--lv-ink-subtle)]">
                    Follow-Up Paths
                  </p>
                  <div className="flex flex-wrap gap-1.5">
                    {selectedNode.follow_ups.map((f, i) => (
                      <button
                        key={i}
                        type="button"
                        onClick={() => setTopicInput(f)}
                        className="rounded-full border border-[var(--lv-border)] px-2.5 py-0.5 text-[11px] text-[var(--lv-ink-muted)] hover:border-[var(--lv-accent)] cursor-pointer"
                      >
                        {f}
                      </button>
                    ))}
                  </div>
                </div>
              )}

              <div className="flex flex-wrap gap-2 border-t border-[var(--lv-border)] pt-3">
                <Button
                  size="sm"
                  variant="secondary"
                  onClick={() =>
                    navigate(`/tutor?prompt=${encodeURIComponent(`Teach me deeply about ${selectedNode.label}`)}`)
                  }
                >
                  <GraduationCap className="h-3.5 w-3.5" /> Tutor
                </Button>
                <Button
                  size="sm"
                  variant="secondary"
                  onClick={() =>
                    navigate(`/lab?prompt=${encodeURIComponent(`Visualize ${selectedNode.label} interactively in 3D`)}`)
                  }
                >
                  <Box className="h-3.5 w-3.5" /> 3D Lab
                </Button>
                <Button
                  size="sm"
                  variant="secondary"
                  onClick={() => navigate(`/practice?topic=${encodeURIComponent(selectedNode.label)}`)}
                >
                  <HelpCircle className="h-3.5 w-3.5" /> Practice
                </Button>
              </div>
            </>
          )}
        </Surface>
      </div>
    </div>
  )
}
