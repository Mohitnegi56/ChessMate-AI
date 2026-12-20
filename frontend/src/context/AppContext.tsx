import { createContext, useContext, useEffect, useMemo, useState, type ReactNode } from 'react'
import { api } from '../services/api'
import type { AIMode, Difficulty } from '../types'

export interface Settings {
  mode: AIMode
  difficulty: Difficulty
  color: 'white' | 'black' | 'random'
  clockMinutes: number          // 0 = no clock
  allowFallback: boolean        // explicit, labelled Stockfish fallback if the neural model is missing
  neuralWeight: number | null   // null = use the difficulty preset
  userId: number
}
const DEFAULTS: Settings = { mode: 'hybrid', difficulty: 'medium', color: 'white', clockMinutes: 10, allowFallback: false, neuralWeight: null, userId: 1 }
const KEY = 'chessmind.settings.v1'

interface Ctx { settings: Settings; update: (p: Partial<Settings>) => void; username: string }
const AppCtx = createContext<Ctx | null>(null)

export function AppProvider({ children }: { children: ReactNode }) {
  const [settings, setSettings] = useState<Settings>(() => {
    try { return { ...DEFAULTS, ...JSON.parse(localStorage.getItem(KEY) || '{}') } } catch { return DEFAULTS }
  })
  const [username, setUsername] = useState('player')
  const update = (p: Partial<Settings>) => setSettings((s) => ({ ...s, ...p }))

  useEffect(() => { try { localStorage.setItem(KEY, JSON.stringify(settings)) } catch { /* private mode */ } }, [settings])
  useEffect(() => {
    api.users().then((users) => {
      const me = users.find((u) => u.id === settings.userId) ?? users[0]
      if (me) { setUsername(me.username); if (me.id !== settings.userId) update({ userId: me.id }) }
    }).catch(() => { /* backend offline: pages show their own error */ })
  }, [settings.userId])

  const value = useMemo(() => ({ settings, update, username }), [settings, username])
  return <AppCtx.Provider value={value}>{children}</AppCtx.Provider>
}

export function useApp() {
  const c = useContext(AppCtx)
  if (!c) throw new Error('useApp outside provider')
  return c
}
