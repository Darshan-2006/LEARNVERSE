import * as React from 'react'
import { BrowserRouter, Navigate, Route, Routes } from 'react-router-dom'
import { AppLayout } from '@/app/layouts/AppLayout'
import { ErrorBoundary, PageLoader } from '@/components/shared/ErrorBoundary'

const HomePage = React.lazy(() =>
  import('@/features/home/HomePage').then((m) => ({ default: m.HomePage })),
)
const TutorPage = React.lazy(() =>
  import('@/features/tutor/TutorPage').then((m) => ({ default: m.TutorPage })),
)
const VideoStudioPage = React.lazy(() =>
  import('@/features/video-studio/VideoStudioPage').then((m) => ({ default: m.VideoStudioPage })),
)
const LaboratoryPage = React.lazy(() =>
  import('@/features/laboratory/LaboratoryPage').then((m) => ({ default: m.LaboratoryPage })),
)
const PracticePage = React.lazy(() =>
  import('@/features/practice/PracticePage').then((m) => ({ default: m.PracticePage })),
)
const LibraryPage = React.lazy(() =>
  import('@/features/library/LibraryPage').then((m) => ({ default: m.LibraryPage })),
)
const KnowledgeSpacePage = React.lazy(() =>
  import('@/features/knowledge-space/KnowledgeSpacePage').then((m) => ({
    default: m.KnowledgeSpacePage,
  })),
)
const SettingsPage = React.lazy(() =>
  import('@/features/settings/SettingsPage').then((m) => ({ default: m.SettingsPage })),
)
const AuthPage = React.lazy(() =>
  import('@/features/auth/AuthPage').then((m) => ({ default: m.AuthPage })),
)

function SuspendedRoute({ children }: { children: React.ReactNode }) {
  return (
    <ErrorBoundary>
      <React.Suspense fallback={<PageLoader />}>{children}</React.Suspense>
    </ErrorBoundary>
  )
}

export function AppRouter() {
  return (
    <BrowserRouter>
      <Routes>
        <Route element={<AppLayout />}>
          <Route
            path="/"
            element={
              <SuspendedRoute>
                <HomePage />
              </SuspendedRoute>
            }
          />
          <Route
            path="/tutor"
            element={
              <SuspendedRoute>
                <TutorPage />
              </SuspendedRoute>
            }
          />
          <Route
            path="/video-studio"
            element={
              <SuspendedRoute>
                <VideoStudioPage />
              </SuspendedRoute>
            }
          />
          <Route
            path="/lab"
            element={
              <SuspendedRoute>
                <LaboratoryPage />
              </SuspendedRoute>
            }
          />
          <Route
            path="/practice"
            element={
              <SuspendedRoute>
                <PracticePage />
              </SuspendedRoute>
            }
          />
          <Route
            path="/library"
            element={
              <SuspendedRoute>
                <LibraryPage />
              </SuspendedRoute>
            }
          />
          <Route
            path="/knowledge"
            element={
              <SuspendedRoute>
                <KnowledgeSpacePage />
              </SuspendedRoute>
            }
          />
          <Route path="/knowledge-space" element={<Navigate to="/knowledge" replace />} />
          <Route
            path="/settings"
            element={
              <SuspendedRoute>
                <SettingsPage />
              </SuspendedRoute>
            }
          />
          <Route
            path="/auth"
            element={
              <SuspendedRoute>
                <AuthPage />
              </SuspendedRoute>
            }
          />
          <Route path="*" element={<Navigate to="/" replace />} />
        </Route>
      </Routes>
    </BrowserRouter>
  )
}
