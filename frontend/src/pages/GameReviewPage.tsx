import { useEffect, useMemo, useState } from 'react'
import { Link, useParams } from 'react-router-dom'
import { Board } from '../components/Board'
import { EvalBar } from '../components/EvalBar'
import { EvalChart } from '../components/EvalChart'
import { Badge, ErrorBox, Spinner, Stat } from '../components/ui'
import { useAsync } from '../hooks/useAsync'
import { api } from '../services/api'
import { cap, fmtEval } from '../services/format'
import type { GameReview } from '../types'

const START = 'rnbqkbnr/pppppppp/8/8/8/8/PPPPPPPP/RNBQKBNR w KQkq - 0 1'
const TONE: Record<string, 'blue' | 'neutral' | 'amber' | 'rose' | 'green'> = { best: 'green', good: 'blue', inaccuracy: 'amber', mistake: 'rose', blunder: 'rose', missed_opportunity: 'amber' }
const LABEL: Record<string, string> = { best: 'Best', good: 'Good', inaccuracy: 'Inaccuracy', mistake: 'Mistake', blunder: 'Blunder', missed_opportunity: 'Missed opportunity' }

export default function GameReviewPage() {
  const id = Number(useParams().id)
  const game = useAsync(() => api.game(id), [id])
  const [review, setReview] = useState<GameReview | null>(null)
  const [busy, setBusy] = useState(false)
  const [err, setErr] = useState<string | null>(null)
  const [depth, setDepth] = useState(10)
  const [ply, setPly] = useState(0)

  const run = (refresh = false) => {
    setBusy(true); setErr(null)
    api.review(id, depth, refresh).then(setReview).catch((e: Error) => setErr(e.message)).finally(() => setBusy(false))
  }
  useEffect(() => { run() }, [id])  // eslint-disable-line react-hooks/exhaustive-deps

  const g = game.data
  const fen = ply === 0 || !g ? START : g.moves[ply - 1].fen_after
  const ev = review?.evaluations[ply]
  const arrow = useMemo(() => (g && ply > 0 ? [[g.moves[ply - 1].uci.slice(0, 2), g.moves[ply - 1].uci.slice(2, 4), '#ff2e88'] as [string, string, string]] : []), [g, ply])
  const chart = review?.evaluations.map((e) => ({ ply: e.ply, cp: e.cp_white })) ?? []
  const cur = review && ply > 0 ? review.moves[ply - 1] : null

  if (game.error) return <ErrorBox message={game.error} />
  if (!g) return <Spinner />
  return (
    <div className="space-y-6">
      <div className="flex flex-wrap items-center justify-between gap-3">
        <div><Link to="/history" className="muted underline">← All games</Link><h1 className="mt-1 text-3xl font-bold">Game review #{g.id}</h1></div>
        <div className="flex items-center gap-2"><label className="muted" htmlFor="rd">Depth</label>
          <select id="rd" className="input w-20" value={depth} onChange={(e) => setDepth(+e.target.value)}>{[8, 10, 12, 14, 16].map((d) => <option key={d}>{d}</option>)}</select>
          <button className="btn-blue" onClick={() => run(true)} disabled={busy}>Re-run review</button><a className="btn-ghost" href={api.exportUrl(g.id)}>Export PGN</a></div>
      </div>
      {err && <ErrorBox message={err} hint={err.includes('Stockfish') ? 'Reviews need Stockfish. See the README for installation.' : undefined} />}
      <div className="grid gap-6 lg:grid-cols-[minmax(0,560px)_1fr]">
        <section>
          <div className="flex gap-3"><EvalBar cp={ev?.cp_white} mate={ev?.mate_white} /><div className="min-w-0 flex-1"><Board fen={fen} orientation={g.player_color} draggable={false} arrows={arrow} /></div></div>
          <div className="mt-3 flex items-center gap-2">
            <button className="btn-ghost" onClick={() => setPly(0)} aria-label="Start">«</button><button className="btn-ghost" onClick={() => setPly(Math.max(0, ply - 1))} aria-label="Previous">‹</button>
            <button className="btn-ghost" onClick={() => setPly(Math.min(g.moves.length, ply + 1))} aria-label="Next">›</button><button className="btn-ghost" onClick={() => setPly(g.moves.length)} aria-label="End">»</button>
            <span className="muted ml-2">Ply {ply}/{g.moves.length}</span></div>
          {cur && <div className="card mt-3 text-sm"><div className="flex items-center gap-2"><b className="text-white">{Math.ceil(cur.ply / 2)}{cur.color === 'white' ? '.' : '...'} {cur.san}</b><Badge tone={TONE[cur.classification]}>{LABEL[cur.classification]}</Badge></div>
            <p className="mt-1 text-mute">Eval {fmtEval(cur.eval_before_cp_white)} → {fmtEval(cur.eval_after_cp_white)} · win chance lost {cur.win_pct_loss.toFixed(1)} pts{cur.best_san && cur.best_san !== cur.san ? ` · engine preferred ${cur.best_san}` : ''}</p></div>}
        </section>
        <section className="space-y-4">
          {busy && <div className="card"><Spinner label="Stockfish is reviewing every position (this can take up to a minute for long games)" /></div>}
          {review && (<>
            <div className="grid grid-cols-2 gap-4"><Stat label="White accuracy" value={`${review.white_accuracy}%`} tone="blue" /><Stat label="Black accuracy" value={`${review.black_accuracy}%`} tone="rose" /></div>
            <div className="card"><h2 className="mb-2 text-lg font-semibold">Summary</h2><p className="text-sm text-zinc-300">{review.summary}</p>
              <table className="mt-3 w-full text-sm"><thead className="text-left text-mute"><tr><th /><th>White</th><th>Black</th></tr></thead><tbody>{Object.keys(LABEL).map((k) => <tr key={k} className="border-t border-line"><td className="py-1"><Badge tone={TONE[k]}>{LABEL[k]}</Badge></td><td>{review.counts.white[k]}</td><td>{review.counts.black[k]}</td></tr>)}</tbody></table>
              <p className="muted mt-3">{review.disclaimer} (depth {review.depth})</p></div>
            <div className="card"><h2 className="mb-2 text-lg font-semibold">Evaluation graph</h2><EvalChart data={chart} current={ply} onSelect={setPly} /></div>
            <div className="card max-h-80 overflow-y-auto"><h2 className="mb-2 text-lg font-semibold">Move by move</h2>
              <table className="w-full text-left text-sm"><tbody>{review.moves.map((m) => (
                <tr key={m.ply} onClick={() => setPly(m.ply)} className={`cursor-pointer border-t border-line hover:bg-raised ${m.ply === ply ? 'bg-raised' : ''}`}>
                  <td className="py-1.5 text-mute">{Math.ceil(m.ply / 2)}{m.color === 'white' ? '.' : '…'}</td><td className="font-semibold text-white">{m.san}</td><td><Badge tone={TONE[m.classification]}>{LABEL[m.classification]}</Badge></td>
                  <td className="text-mute">{m.best_san && m.best_san !== m.san ? `best ${m.best_san}` : ''}</td><td className="text-right text-mute">{cap(m.color)}</td></tr>))}</tbody></table></div>
          </>)}
        </section>
      </div>
    </div>
  )
}
