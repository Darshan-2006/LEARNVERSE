import { create } from 'zustand'
import { persist } from 'zustand/middleware'
import type { User } from '@/types/api'

export type ThemeMode = 'light' | 'dark' | 'system'

interface AppState {
  theme: ThemeMode
  sidebarCollapsed: boolean
  commandPaletteOpen: boolean
  accessToken: string | null
  refreshToken: string | null
  user: User | null
  activeSessionId: string | null
  activeTopic: string | null
  setTheme: (theme: ThemeMode) => void
  toggleSidebar: () => void
  setCommandPaletteOpen: (open: boolean) => void
  setAuth: (user: User, accessToken: string, refreshToken: string) => void
  setTokens: (accessToken: string, refreshToken: string) => void
  setUser: (user: User | null) => void
  setActiveSession: (sessionId: string | null, topic?: string | null) => void
  clearAuth: () => void
}

export const useAppStore = create<AppState>()(
  persist(
    (set) => ({
      theme: 'light',
      sidebarCollapsed: false,
      commandPaletteOpen: false,
      accessToken: null,
      refreshToken: null,
      user: null,
      activeSessionId: null,
      activeTopic: null,
      setTheme: (theme) => set({ theme }),
      toggleSidebar: () => set((s) => ({ sidebarCollapsed: !s.sidebarCollapsed })),
      setCommandPaletteOpen: (commandPaletteOpen) => set({ commandPaletteOpen }),
      setAuth: (user, accessToken, refreshToken) => set({ user, accessToken, refreshToken }),
      setTokens: (accessToken, refreshToken) => set({ accessToken, refreshToken }),
      setUser: (user) => set({ user }),
      setActiveSession: (activeSessionId, topic) =>
        set((s) => ({
          activeSessionId,
          activeTopic: topic !== undefined ? topic : s.activeTopic,
        })),
      clearAuth: () =>
        set({
          user: null,
          accessToken: null,
          refreshToken: null,
          activeSessionId: null,
          activeTopic: null,
        }),
    }),
    {
      name: 'learnverse-session-v1',
      partialize: (state) => ({
        theme: state.theme,
        sidebarCollapsed: state.sidebarCollapsed,
        accessToken: state.accessToken,
        refreshToken: state.refreshToken,
        user: state.user,
        activeSessionId: state.activeSessionId,
        activeTopic: state.activeTopic,
      }),
    },
  ),
)
