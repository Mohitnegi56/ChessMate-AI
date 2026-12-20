import type { AIMode, AnalyzeResponse, Difficulty, GameDetail, GameReview, GameSummary, HistoryRow, Metrics, ModelStatus, PredictResponse, User, UserStats } from '../types'

export class ApiError extends Error {
  constructor(public status: number, message: string, public code?: string) { super(message) }
}

async function request<T>(path: string, init?: RequestInit): Promise<T> {
  let res: Response
  try {
    res = await fetch(`/api${path}`, { headers: { 'Content-Type': 'application/json' }, ...init })
  } catch {
    throw new ApiError(0, 'Cannot reach the backend. Start it with: uvicorn app.main:app --reload --port 8001.', 'offline')
  }
  if (!res.ok) {
    let detail = res.statusText, code: string | undefined
    try {
      const j = await res.json()
      code = j.code
      detail = typeof j.detail === 'string' ? j.detail : Array.isArray(j.detail) ? j.detail.map((d: { msg: string }) => d.msg).join('; ') : detail
    } catch { /* keep statusText */ }
    throw new ApiError(res.status, detail, code)
  }
  return res.json() as Promise<T>
}
const post = <T,>(path: string, body: unknown) => request<T>(path, { method: 'POST', body: JSON.stringify(body) })

export interface PredictOptions { mode: AIMode; difficulty: Difficulty; allowFallback: boolean; neuralWeight: number | null }

export const api = {
  validate: (fen: string) => post<{ valid: boolean; error: string | null; fen: string | null }>('/chess/validate', { fen }),
  predict: (fen: string, o: PredictOptions) =>
    post<PredictResponse>('/ai/predict', { fen, mode: o.mode, difficulty: o.difficulty, allow_fallback: o.allowFallback, ...(o.neuralWeight !== null ? { hybrid_neural_weight: o.neuralWeight } : {}) }),
  analyze: (fen: string, depth: number, multipv: number) => post<AnalyzeResponse>('/ai/analyze', { fen, depth, multipv }),
  evaluate: (fen: string) => post<{ stockfish: { cp_white: number; mate_white: number | null } | null; neural: { value_white?: number; available?: boolean } | null }>('/ai/evaluate', { fen }),
  saveGame: (g: { user_id: number; player_color: string; ai_mode: AIMode; difficulty: Difficulty; moves: string[]; result?: string; termination?: string; duration_seconds: number }) => post<GameSummary>('/games', g),
  games: (userId: number, limit = 100) => request<GameSummary[]>(`/games?user_id=${userId}&limit=${limit}`),
  game: (id: number) => request<GameDetail>(`/games/${id}`),
  review: (id: number, depth?: number, refresh = false) => request<GameReview>(`/games/${id}/review?${depth ? `depth=${depth}&` : ''}refresh=${refresh}`),
  exportUrl: (id: number) => `/api/games/${id}/export`,
  users: () => request<User[]>('/users'),
  createUser: (username: string) => post<User>('/users', { username }),
  stats: (id: number) => request<UserStats>(`/users/${id}/statistics`),
  modelStatus: () => request<ModelStatus>('/model/status'),
  metrics: () => request<{ available: boolean; message: string | null; metrics: Metrics | null }>('/model/metrics'),
  performance: () => request<{ available: boolean; message: string | null; history: { epochs: HistoryRow[] } | null }>('/model/performance'),
}
