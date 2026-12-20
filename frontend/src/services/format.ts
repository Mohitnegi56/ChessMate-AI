export const fmtEval = (cp: number | null | undefined, mate?: number | null) =>
  mate !== null && mate !== undefined ? `${mate > 0 ? '+' : '-'}M${Math.abs(mate)}` : cp === null || cp === undefined ? '–' : `${cp >= 0 ? '+' : ''}${(cp / 100).toFixed(2)}`

/** White's share of the eval bar, 0..1 */
export const whiteShare = (cp: number | null | undefined, mate?: number | null) => {
  if (mate !== null && mate !== undefined) return mate > 0 ? 1 : 0
  if (cp === null || cp === undefined) return 0.5
  return 1 / (1 + Math.exp(-cp / 250))
}
export const pct = (x: number | undefined | null, d = 1) => (x === undefined || x === null ? '–' : `${(x * 100).toFixed(d)}%`)
export const fmtDuration = (s: number) => `${Math.floor(s / 60)}:${String(s % 60).padStart(2, '0')}`
export const cap = (s: string) => s.charAt(0).toUpperCase() + s.slice(1)
export const modeLabel = (m: string) => ({ neural: 'Neural AI', stockfish: 'Stockfish', hybrid: 'Hybrid AI' } as Record<string, string>)[m] ?? m
