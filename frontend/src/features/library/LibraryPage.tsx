import { useQuery, useQueryClient } from '@tanstack/react-query'
import {
  ArrowUpRight,
  BookOpen,
  Edit3,
  FileText,
  FolderPlus,
  MessageSquare,
  Plus,
  RefreshCw,
  Search,
  Sparkles,
  Star,
  Trash2,
  Upload,
} from 'lucide-react'
import * as React from 'react'
import { Link } from 'react-router-dom'
import { TiptapNoteEditor } from '@/components/editor/TiptapNoteEditor'
import { Badge, Button, Input, LinkButton, Surface } from '@/components/ui/primitives'
import { documentsApi, lessonsApi, libraryApi } from '@/services/learnverseApi'
import { useAppStore } from '@/stores/appStore'
import type { DocumentQueryHit } from '@/types/api'

type LibraryFilter =
  | 'all'
  | 'session'
  | 'conversation'
  | 'scene_3d'
  | 'lessons'
  | 'assessment'
  | 'knowledge_graph'
  | 'documents'
  | 'note'

export function LibraryPage() {
  const user = useAppStore((s) => s.user)
  const queryClient = useQueryClient()

  const [filter, setFilter] = React.useState<LibraryFilter>('all')
  const [favoritesOnly, setFavoritesOnly] = React.useState(false)
  const [renamingId, setRenamingId] = React.useState<string | null>(null)
  const [renameDraft, setRenameDraft] = React.useState('')
  const [search, setSearch] = React.useState('')
  const [semanticQuery, setSemanticQuery] = React.useState('')
  const [semanticHits, setSemanticHits] = React.useState<DocumentQueryHit[] | null>(null)
  const [searchingRag, setSearchingRag] = React.useState(false)

  const [noteTitle, setNoteTitle] = React.useState('')
  const [noteBody, setNoteBody] = React.useState('')
  const [collectionName, setCollectionName] = React.useState('')
  const [selectedCollectionId, setSelectedCollectionId] = React.useState<string>('')
  const [uploading, setUploading] = React.useState(false)
  const [error, setError] = React.useState<string | null>(null)
  const uploadRef = React.useRef<HTMLInputElement>(null)

  const docsQuery = useQuery({
    queryKey: ['documents'],
    queryFn: () => documentsApi.list(),
    enabled: Boolean(user),
  })

  const lessonsQuery = useQuery({
    queryKey: ['lessons'],
    queryFn: () => lessonsApi.list(),
    enabled: Boolean(user),
  })

  const itemsQuery = useQuery({
    queryKey: ['library-items', filter, favoritesOnly, search],
    queryFn: () =>
      libraryApi.listItems({
        item_type:
          filter !== 'all' && filter !== 'documents' && filter !== 'lessons' ? filter : undefined,
        favorites_only: favoritesOnly || undefined,
        q: search || undefined,
      }),
    enabled: Boolean(user),
  })

  const collectionsQuery = useQuery({
    queryKey: ['library-collections'],
    queryFn: () => libraryApi.listCollections(),
    enabled: Boolean(user),
  })

  const handleUpload = async (e: React.ChangeEvent<HTMLInputElement>) => {
    const file = e.target.files?.[0]
    if (!file || !user) return
    setError(null)
    setUploading(true)
    try {
      await documentsApi.upload(file, file.name)
      await queryClient.invalidateQueries({ queryKey: ['documents'] })
      await queryClient.invalidateQueries({ queryKey: ['analytics-summary'] })
    } catch (err) {
      setError(err instanceof Error ? err.message : 'Upload failed.')
    } finally {
      setUploading(false)
      e.target.value = ''
    }
  }

  const handleSemanticSearch = async (e: React.FormEvent) => {
    e.preventDefault()
    if (!user || semanticQuery.trim().length < 2) return
    setSearchingRag(true)
    setError(null)
    try {
      const res = await documentsApi.query({ query: semanticQuery.trim(), top_k: 6 })
      setSemanticHits(res.data)
    } catch (err) {
      setError(err instanceof Error ? err.message : 'Knowledge search failed.')
    } finally {
      setSearchingRag(false)
    }
  }

  const handleCreateNote = async (e: React.FormEvent) => {
    e.preventDefault()
    if (!user || !noteTitle.trim()) return
    setError(null)
    try {
      await libraryApi.createItem({
        item_type: 'note',
        title: noteTitle.trim(),
        summary: noteBody.slice(0, 160),
        content_markdown: noteBody,
        collection_id: selectedCollectionId || null,
      })
      setNoteTitle('')
      setNoteBody('')
      await queryClient.invalidateQueries({ queryKey: ['library-items'] })
      await queryClient.invalidateQueries({ queryKey: ['analytics-summary'] })
    } catch (err) {
      setError(err instanceof Error ? err.message : 'Unable to save note.')
    }
  }

  const handleCreateCollection = async (e: React.FormEvent) => {
    e.preventDefault()
    if (!user || !collectionName.trim()) return
    await libraryApi.createCollection({ name: collectionName.trim() })
    setCollectionName('')
    await queryClient.invalidateQueries({ queryKey: ['library-collections'] })
  }

  const documents = docsQuery.data?.data ?? []
  const lessons = lessonsQuery.data?.data ?? []
  const savedItems = itemsQuery.data?.data ?? []
  const collections = collectionsQuery.data?.data ?? []

  const qLower = search.trim().toLowerCase()
  const filteredDocs = documents.filter((d) => !qLower || d.title.toLowerCase().includes(qLower))
  const filteredLessons = lessons.filter((l) => !qLower || l.title.toLowerCase().includes(qLower))

  return (
    <div className="space-y-6">
      <div className="flex flex-col sm:flex-row sm:items-end justify-between gap-4">
        <div>
          <h1 className="font-display text-3xl font-semibold">My Learning Library</h1>
          <p className="text-sm text-[var(--lv-ink-muted)]">
            Uploaded study materials, RAG vector status, lesson blueprints, notes, and collections.
          </p>
        </div>
        {user && (
          <div className="flex items-center gap-2">
            <input
              ref={uploadRef}
              type="file"
              accept=".pdf,.docx,.pptx,.txt,.md,.csv,.png,.jpg,.jpeg,.webp"
              className="hidden"
              onChange={handleUpload}
            />
            <Button size="sm" disabled={uploading} onClick={() => uploadRef.current?.click()}>
              <Upload className="w-3.5 h-3.5" />
              {uploading ? 'Extracting & Indexing...' : 'Upload document'}
            </Button>
          </div>
        )}
      </div>

      {!user ? (
        <Surface className="p-8 text-center space-y-3">
          <BookOpen className="w-8 h-8 text-[var(--lv-accent)] mx-auto" />
          <h2 className="font-display text-xl font-semibold">Personal Library requires sign-in</h2>
          <p className="text-sm text-[var(--lv-ink-muted)] max-w-md mx-auto">
            Sign in to upload textbooks, slides, and images, index them into Qdrant, and organize
            collections.
          </p>
          <LinkButton to="/auth">Sign in / Register</LinkButton>
        </Surface>
      ) : (
        <>
          {error && (
            <p className="text-xs text-[var(--lv-danger)] bg-red-500/10 border border-red-500/20 px-4 py-2 rounded-xl">
              {error}
            </p>
          )}

          {/* Semantic Knowledge Query Bar */}
          <Surface muted className="p-4 space-y-3">
            <form onSubmit={handleSemanticSearch} className="flex flex-col sm:flex-row gap-2">
              <div className="relative flex-1">
                <Sparkles className="w-4 h-4 text-[var(--lv-accent)] absolute left-3 top-3" />
                <Input
                  value={semanticQuery}
                  onChange={(e) => setSemanticQuery(e.target.value)}
                  placeholder="Semantic search across your indexed PDFs, slides, and notes..."
                  className="pl-9"
                />
              </div>
              <Button type="submit" size="md" disabled={searchingRag || semanticQuery.trim().length < 2}>
                {searchingRag ? 'Searching...' : 'Search Knowledge'}
              </Button>
            </form>
            {semanticHits !== null && (
              <div className="space-y-2 pt-1">
                <div className="flex items-center justify-between text-xs">
                  <span className="font-semibold">
                    Retrieved Passages ({semanticHits.length})
                  </span>
                  <button
                    type="button"
                    onClick={() => setSemanticHits(null)}
                    className="text-[var(--lv-ink-subtle)] hover:text-[var(--lv-ink)] cursor-pointer"
                  >
                    Clear results
                  </button>
                </div>
                {semanticHits.length === 0 ? (
                  <p className="text-xs text-[var(--lv-ink-subtle)]">
                    No matching passages found across your indexed documents.
                  </p>
                ) : (
                  <div className="grid grid-cols-1 md:grid-cols-2 gap-2.5">
                    {semanticHits.map((hit) => (
                      <div
                        key={hit.chunk_id}
                        className="p-3 rounded-xl bg-[var(--lv-surface)] border border-[var(--lv-border)] text-xs space-y-1"
                      >
                        <div className="flex items-center justify-between gap-2">
                          <span className="font-semibold truncate">{hit.document_title}</span>
                          <Badge tone="cyan">
                            {hit.page_number ? `p.${hit.page_number}` : 'Chunk'} ·{' '}
                            {hit.score.toFixed(2)}
                          </Badge>
                        </div>
                        <p className="text-[var(--lv-ink-muted)] line-clamp-3">{hit.content}</p>
                      </div>
                    ))}
                  </div>
                )}
              </div>
            )}
          </Surface>

          {/* Filter & Search Bar */}
          <div className="flex flex-col md:flex-row md:items-center justify-between gap-3">
            <div className="flex flex-wrap gap-1.5">
              {(
                [
                  ['all', 'All'],
                  ['session', 'Sessions'],
                  ['conversation', 'Tutor Chats'],
                  ['scene_3d', '3D Models'],
                  ['lessons', 'Videos'],
                  ['assessment', 'Practice'],
                  ['knowledge_graph', 'Knowledge Maps'],
                  ['documents', 'Documents'],
                  ['note', 'Notes'],
                ] as const
              ).map(([id, label]) => (
                <Button
                  key={id}
                  size="sm"
                  variant={filter === id ? 'primary' : 'secondary'}
                  onClick={() => setFilter(id)}
                >
                  {label}
                </Button>
              ))}
              <Button
                size="sm"
                variant={favoritesOnly ? 'primary' : 'ghost'}
                onClick={() => setFavoritesOnly((f) => !f)}
              >
                <Star className="w-3.5 h-3.5" />
                Favorites
              </Button>
            </div>

            <div className="relative w-full md:w-72">
              <Search className="w-4 h-4 text-[var(--lv-ink-subtle)] absolute left-3 top-3" />
              <Input
                value={search}
                onChange={(e) => setSearch(e.target.value)}
                placeholder="Filter library items..."
                className="pl-9"
              />
            </div>
          </div>

          <div className="grid grid-cols-1 lg:grid-cols-12 gap-6">
            {/* Collections & Study Note Composer */}
            <div className="lg:col-span-5 space-y-5">
              <Surface className="p-5 space-y-4">
                <h2 className="font-display text-lg font-semibold">New Study Note</h2>
                <form onSubmit={handleCreateNote} className="space-y-3">
                  <Input
                    required
                    value={noteTitle}
                    onChange={(e) => setNoteTitle(e.target.value)}
                    placeholder="Note title (e.g., Divergence Theorem Intuition)"
                  />
                  <select
                    value={selectedCollectionId}
                    onChange={(e) => setSelectedCollectionId(e.target.value)}
                    className="w-full h-10 px-3 rounded-xl text-xs bg-[var(--lv-surface)] border border-[var(--lv-border-strong)]"
                  >
                    <option value="">No collection</option>
                    {collections.map((c) => (
                      <option key={c.id} value={c.id}>
                        {c.name}
                      </option>
                    ))}
                  </select>
                  <TiptapNoteEditor initialContent={noteBody} onChange={setNoteBody} />
                  <Button type="submit" size="sm" className="w-full">
                    <Plus className="w-3.5 h-3.5" />
                    Save Note to Library
                  </Button>
                </form>
              </Surface>

              <Surface muted className="p-5 space-y-3">
                <div className="flex items-center gap-2 text-sm font-semibold">
                  <FolderPlus className="w-4 h-4 text-[var(--lv-accent)]" />
                  Collections ({collections.length})
                </div>
                <form onSubmit={handleCreateCollection} className="flex gap-2">
                  <Input
                    value={collectionName}
                    onChange={(e) => setCollectionName(e.target.value)}
                    placeholder="New collection name..."
                    className="h-9 text-xs"
                  />
                  <Button type="submit" size="sm" variant="secondary">
                    Add
                  </Button>
                </form>
                <div className="flex flex-wrap gap-1.5">
                  {collections.map((col) => (
                    <Badge key={col.id} tone="accent">
                      {col.name}
                    </Badge>
                  ))}
                </div>
              </Surface>
            </div>

            {/* Library Inventory */}
            <div className="lg:col-span-7 space-y-4">
              {(filter === 'all' || filter === 'documents') && (
                <Surface className="p-5 space-y-3">
                  <h3 className="text-sm font-semibold">
                    Uploaded Documents ({filteredDocs.length})
                  </h3>
                  {filteredDocs.length === 0 ? (
                    <p className="text-xs text-[var(--lv-ink-subtle)]">
                      No documents uploaded yet. Upload PDFs, DOCX, PPTX, TXT, or images above.
                    </p>
                  ) : (
                    <div className="space-y-2.5">
                      {filteredDocs.map((doc) => (
                        <div
                          key={doc.id}
                          className="p-3.5 rounded-xl border border-[var(--lv-border)] space-y-1.5"
                        >
                          <div className="flex items-center justify-between gap-3">
                            <div className="flex items-center gap-3 min-w-0">
                              <FileText className="w-4 h-4 text-[var(--lv-cyan)] shrink-0" />
                              <div className="min-w-0">
                                <p className="text-sm font-medium truncate">{doc.title}</p>
                                <p className="text-[11px] text-[var(--lv-ink-subtle)] truncate">
                                  {doc.original_filename} ·{' '}
                                  {Math.max(1, Math.round(doc.file_size_bytes / 1024))} KB
                                  {doc.page_count ? ` · ${doc.page_count} page(s)` : ''}
                                </p>
                              </div>
                            </div>
                            <div className="flex items-center gap-1.5 shrink-0">
                              <Badge
                                tone={
                                  doc.processing_status === 'indexed'
                                    ? 'success'
                                    : doc.processing_status === 'failed'
                                      ? 'warning'
                                      : 'neutral'
                                }
                              >
                                {doc.processing_status}
                              </Badge>
                              <Link
                                to={`/tutor?document=${doc.id}`}
                                title="Ask Tutor about this document"
                                className="p-1.5 text-[var(--lv-ink-subtle)] hover:text-[var(--lv-accent)]"
                              >
                                <MessageSquare className="w-4 h-4" />
                              </Link>
                              <button
                                type="button"
                                aria-label="Reprocess document"
                                title="Reprocess & reindex"
                                onClick={async () => {
                                  await documentsApi.reprocess(doc.id)
                                  await queryClient.invalidateQueries({ queryKey: ['documents'] })
                                }}
                                className="p-1.5 text-[var(--lv-ink-subtle)] hover:text-[var(--lv-ink)] cursor-pointer"
                              >
                                <RefreshCw className="w-4 h-4" />
                              </button>
                              <button
                                type="button"
                                aria-label="Delete document"
                                onClick={async () => {
                                  await documentsApi.remove(doc.id)
                                  await queryClient.invalidateQueries({ queryKey: ['documents'] })
                                }}
                                className="p-1.5 text-[var(--lv-ink-subtle)] hover:text-[var(--lv-danger)] cursor-pointer"
                              >
                                <Trash2 className="w-4 h-4" />
                              </button>
                            </div>
                          </div>
                          {doc.extraction_summary && (
                            <p className="text-[11px] text-[var(--lv-ink-muted)] pl-7">
                              {doc.extraction_summary}
                            </p>
                          )}
                          {doc.error_message && (
                            <p className="text-[11px] text-[var(--lv-danger)] pl-7">
                              {doc.error_message}
                            </p>
                          )}
                        </div>
                      ))}
                    </div>
                  )}
                </Surface>
              )}

              {(filter === 'all' || filter === 'lessons') && (
                <Surface className="p-5 space-y-3">
                  <h3 className="text-sm font-semibold">
                    Lesson Blueprints ({filteredLessons.length})
                  </h3>
                  {filteredLessons.length === 0 ? (
                    <p className="text-xs text-[var(--lv-ink-subtle)]">
                      No lesson blueprints created yet.
                    </p>
                  ) : (
                    <div className="space-y-2">
                      {filteredLessons.map((lesson) => (
                        <Link
                          key={lesson.id}
                          to={`/video-studio?lesson=${lesson.id}`}
                          className="block p-3 rounded-xl border border-[var(--lv-border)] hover:border-[var(--lv-accent)] transition-colors"
                        >
                          <div className="flex items-center justify-between gap-2">
                            <span className="text-sm font-medium">{lesson.title}</span>
                            <Badge tone="cyan">{lesson.difficulty_level}</Badge>
                          </div>
                          <p className="text-xs text-[var(--lv-ink-muted)] mt-1 line-clamp-1">
                            {lesson.topic_prompt}
                          </p>
                        </Link>
                      ))}
                    </div>
                  )}
                </Surface>
              )}

              {filter !== 'documents' && filter !== 'lessons' && (
                <Surface className="p-5 space-y-3">
                  <h3 className="text-sm font-semibold">Saved Items ({savedItems.length})</h3>
                  {savedItems.length === 0 ? (
                    <p className="text-xs text-[var(--lv-ink-subtle)]">
                      No saved notes, explanations, or visualizations match your filter.
                    </p>
                  ) : (
                    <div className="space-y-2">
                      {savedItems.map((item) => (
                        <div
                          key={item.id}
                          className="p-3.5 rounded-xl border border-[var(--lv-border)] flex items-start justify-between gap-3"
                        >
                          <div className="space-y-1 min-w-0 flex-1">
                            <div className="flex flex-wrap items-center gap-2">
                              <Badge tone="accent">{item.item_type}</Badge>
                              {item.topic_label && <Badge tone="neutral">{item.topic_label}</Badge>}
                              {renamingId === item.id ? (
                                <form
                                  className="flex items-center gap-1.5"
                                  onSubmit={async (e) => {
                                    e.preventDefault()
                                    if (!renameDraft.trim()) return
                                    await libraryApi.updateItem(item.id, { title: renameDraft.trim() })
                                    setRenamingId(null)
                                    await queryClient.invalidateQueries({ queryKey: ['library-items'] })
                                  }}
                                >
                                  <Input
                                    value={renameDraft}
                                    onChange={(e) => setRenameDraft(e.target.value)}
                                    className="h-7 text-xs w-48"
                                  />
                                  <Button type="submit" size="sm">
                                    Save
                                  </Button>
                                </form>
                              ) : (
                                <p className="text-sm font-semibold truncate">{item.title}</p>
                              )}
                            </div>
                            {item.summary && (
                              <p className="text-xs text-[var(--lv-ink-muted)] line-clamp-2">
                                {item.summary}
                              </p>
                            )}
                          </div>
                          <div className="flex items-center gap-1 shrink-0">
                            {item.reopen_route && (
                              <LinkButton to={item.reopen_route} size="sm" variant="secondary">
                                Reopen
                                <ArrowUpRight className="w-3.5 h-3.5" />
                              </LinkButton>
                            )}
                            <button
                              type="button"
                              aria-label="Toggle favorite"
                              onClick={async () => {
                                await libraryApi.updateItem(item.id, {
                                  is_favorite: !item.is_favorite,
                                })
                                await queryClient.invalidateQueries({ queryKey: ['library-items'] })
                              }}
                              className={`p-1.5 cursor-pointer ${
                                item.is_favorite
                                  ? 'text-amber-500'
                                  : 'text-[var(--lv-ink-subtle)] hover:text-amber-500'
                              }`}
                            >
                              <Star className="w-4 h-4" />
                            </button>
                            <button
                              type="button"
                              aria-label="Rename item"
                              onClick={() => {
                                setRenamingId(item.id)
                                setRenameDraft(item.title)
                              }}
                              className="p-1.5 text-[var(--lv-ink-subtle)] hover:text-[var(--lv-ink)] cursor-pointer"
                            >
                              <Edit3 className="w-4 h-4" />
                            </button>
                            <button
                              type="button"
                              aria-label="Delete saved item"
                              onClick={async () => {
                                await libraryApi.deleteItem(item.id)
                                await queryClient.invalidateQueries({ queryKey: ['library-items'] })
                              }}
                              className="p-1.5 text-[var(--lv-ink-subtle)] hover:text-[var(--lv-danger)] cursor-pointer"
                            >
                              <Trash2 className="w-4 h-4" />
                            </button>
                          </div>
                        </div>
                      ))}
                    </div>
                  )}
                </Surface>
              )}
            </div>
          </div>
        </>
      )}
    </div>
  )
}
