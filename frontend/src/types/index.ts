export type AIMode = 'neural' | 'stockfish' | 'hybrid'
export type Difficulty = 'beginner' | 'easy' | 'medium' | 'hard' | 'expert'

export interface Candidate {
  uci: string
  san: string
  neural_prob?: number
  stockfish_cp?: number
  stockfish_mate?: number | null
  combined_score?: number
}
export interface PredictResponse {
  move: string
  san: string
  mode_used: string
  fallback: boolean
  confidence: number | null
  eval_cp_white: number | null
  mate_white?: number | null
  depth: number | null
  candidates: Candidate[]
  explanation: string
  latency_ms?: number
}
export interface SfLine { rank: number; uci: string; san: string; cp_white: number; mate_white: number | null; depth: number; pv: string[] }
export interface AnalyzeResponse {
  fen: string
  stockfish: { available: boolean; depth: number; best_move: string | null; best_san: string | null; cp_white: number | null; mate_white: number | null; candidates: SfLine[] }
  neural: { available: boolean; error: string | null; value_white?: number; latency_ms?: number; top_moves?: { uci: string; san: string; prob: number }[] }
  comparison: null | { same_top_move: boolean; neural_top_in_stockfish_top: boolean; neural_top: string | null; stockfish_top: string; stockfish_value_white: number; neural_value_white: number; value_gap: number }
  explanation: string
}
export interface GameSummary {
  id: number; user_id: number; player_color: 'white' | 'black'; ai_mode: AIMode; difficulty: Difficulty; num_plies: number
  duration_seconds: number; created_at: string; result: string | null; termination: string | null; user_outcome: 'win' | 'loss' | 'draw' | 'unfinished' | null
}
export interface GameDetail extends GameSummary { pgn: string; final_fen: string; moves: { ply: number; san: string; uci: string; fen_after: string }[] }
export interface ReviewMove { ply: number; san: string; color: 'white' | 'black'; classification: string; best_san: string | null; eval_before_cp_white: number; eval_after_cp_white: number; win_pct_loss: number }
export interface GameReview {
  game_id: number; depth: number; white_accuracy: number; black_accuracy: number
  counts: Record<'white' | 'black', Record<string, number>>
  evaluations: { ply: number; cp_white: number; mate_white: number | null }[]
  moves: ReviewMove[]; summary: string; disclaimer: string
}
export interface UserStats { user_id: number; games_played: number; wins: number; losses: number; draws: number; win_rate: number; by_mode: Record<string, { win: number; loss: number; draw: number }> }
export interface User { id: number; username: string; created_at: string }
export interface ModelStatus {
  neural: { available: boolean; checkpoint_path: string; checkpoint_exists: boolean; device: string | null; parameters: number | null; error: string | null; trained_at: string | null }
  stockfish: { available: boolean; path: string | null; version: string | null }
}
export interface Metrics {
  generated_at: string
  dataset: { source: string; stockfish: string; label_depth: number; splits: Record<string, number>; split_method: string }
  model: { config: Record<string, number>; parameters: number; best_epoch: number | null; trained_at: string | null }
  test: Record<string, number>
  by_phase: Record<string, { positions: number; top1: number }>
  latency: { mean_ms: number; p50_ms: number; p95_ms: number; runs: number; device: string }
  notes: string[]
}
export interface HistoryRow { epoch: number; train_policy_loss: number; train_value_loss: number; val_policy_loss: number; val_value_loss: number; val_top1: number; val_top3: number }
