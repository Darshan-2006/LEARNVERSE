import { MotionConfig } from 'framer-motion'
import { AppProviders } from '@/app/providers/AppProviders'
import { AppRouter } from '@/app/router/AppRouter'
import { useAppStore } from '@/stores/appStore'

export function App() {
  const reducedMotion = useAppStore((s) => s.user?.preference?.reduced_motion ?? false)

  return (
    <MotionConfig reducedMotion={reducedMotion ? 'always' : 'user'}>
      <AppProviders>
        <AppRouter />
      </AppProviders>
    </MotionConfig>
  )
}
