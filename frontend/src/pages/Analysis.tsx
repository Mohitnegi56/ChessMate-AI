import { Chess, type Square } from 'chess.js'
import { useEffect, useMemo, useRef, useState } from 'react'
import { Board } from '../components/Board'
import { EvalBar } from '../components/EvalBar'
import { EvalChart } from '../components/EvalChart'
import { Badge, ErrorBox, Spinner } from '../components/ui'
import { api } from '../services/api'
import { fmtEval, pct } from '../services/format'
import type { AnalyzeResponse } from '../types'

const START = 'rnbqkbnr/pppppppp/8/8/8/8/PPPPPPPP/RNBQKBNR w KQkq - 0 1'

export default function Analysis() {
  const [fens, setFens] = useState<string[]>([START])
  const [sans, setSans] = useState<string[]>([])
  const [idx, setIdx] = useState(0)
  const [input, setInput] = useState(START)
  const [depth, setDepth] = useState(14)
  const [multipv, setMultipv] = useState(3)
  const [res, setRes] = useState<AnalyzeResponse | null>(null)
  const [loading, setLoading] = useState(false)
  const [error, setError] = useState<string | null>(null)
  const [flipped, setFlipped] = useState(false)
  const [evals, setEvals] = useState<Record<string, number>>({})
  const token = useRef(0)
  const fen = fens[idx]

  useEffect(() => {
    const t = ++token.current
    setLoading(true); setError(null)
    const timer = setTimeout(() => {
      api.analyze(fen, depth, multipv).then((r) => {
        if (t !== token.current) return
        setRes(r)
        if (r.stockfish.cp_white !== null) setEvals((e) => ({ ...e, [fen]: r.stockfish.mate_white !== null ? (r.stockfish.mate_white > 0 ? 1000 : -1000) : r.stockfish.cp_white as number }))
      }).catch((e: Error) => { if (t === token.current) { setRes(null); setError(e.message) } }).finally(() => { if (t === token.current) setLoading(false) })
    }, 250)
    return () => clearTimeout(timer)
  }, [fen, depth, multipv])

  const loadFen = async () => {
    const v = await api.validate(input).catch((e: Error) => ({ valid: false, error: e.message, fen: null }))
    if (!v.valid || !v.fen) { setError(`Invalid FEN: ${v.error}`); return }
    setFens([v.fen]); setSans([]); setIdx(0); setEvals({}); setInput(v.fen)
  }

  const onDrop = (from: string, to: string) => {
    const g = new Chess(fen)
    const piece = g.get(from as Square)
    try {
      const m = g.move({ from: from as Square, to: to as Square, promotion: piece?.type === 'p' && (to[1] === '8' || to[1] === '1') ? 'q' : undefined })
      setFens([...fens.slice(0, idx + 1), g.fen()]); setSans([...sans.slice(0, idx), m.san]); setIdx(idx + 1); return true
    } catch { return false }
  }

  const arrows = useMemo(() => {
    const a: [string, string, string][] = []
    const sf = res?.stockfish.best_move, nn = res?.neural.top_moves?.[0]?.uci
    if (nn) a.push([nn.slice(0, 2), nn.slice(2, 4), '#ff2e88'])
    if (sf) a.push([sf.slice(0, 2), sf.slice(2, 4), '#3da5e8'])
    return a
  }, [res])

  const chart = fens.map((f, ply) => ({ ply, cp: evals[f] })).filter((p) => p.cp !== undefined) as { ply: number; cp: number }[]
  const sf = res?.stockfish, nn = res?.neural

  return (
    <div className="space-y-6">
      <h1 className="text-3xl font-bold">Position analysis</h1>
      <div className="grid gap-6 lg:grid-cols-[minmax(0,620px)_1fr]">
        <section>
          <div className="flex gap-3">
            <EvalBar cp={sf?.cp_white} mate={sf?.mate_white} flipped={flipped} />
            <div className="min-w-0 flex-1"><Board fen={fen} orientation={flipped ? 'black' : 'white'} onDrop={onDrop} arrows={arrows} /></div>
          </div>
          <div className="mt-3 flex flex-wrap items-center gap-2">
            <button className="btn-ghost" onClick={() => setIdx(0)} disabled={idx === 0} aria-label="First position">«</button>
            <button className="btn-ghost" onClick={() => setIdx(idx - 1)} disabled={idx === 0} aria-label="Previous">‹</button>
            <button className="btn-ghost" onClick={() => setIdx(idx + 1)} disabled={idx >= fens.length - 1} aria-label="Next">›</button>
            <button className="btn-ghost" onClick={() => setIdx(fens.length - 1)} disabled={idx >= fens.length - 1} aria-label="Last position">»</button>
            <button className="btn-ghost" onClick={() => setFlipped(!flipped)}>Flip</button>
            <span className="muted ml-auto"><span className="text-rose-400">■</span> network top move &nbsp; <span className="text-cerulean-400">■</span> Stockfish best</span>
          </div>
          {sans.length > 0 && <p className="mt-2 text-sm text-zinc-300">{sans.map((s, i) => <button key={i} onClick={() => setIdx(i + 1)} className={`mr-2 rounded px-1 ${i + 1 === idx ? 'bg-rose-900 text-rose-300' : 'hover:text-white'}`}>{i % 2 === 0 ? `${i / 2 + 1}.` : ''}{s}</button>)}</p>}
          <div className="card mt-4">
            <label className="label" htmlFor="fen-in">FEN position</label>
            <div className="flex gap-2"><input id="fen-in" className="input text-xs" value={input} onChange={(e) => setInput(e.target.value)} onKeyDown={(e) => e.key === 'Enter' && loadFen()} /><button className="btn-blue" onClick={loadFen}>Analyze FEN</button></div>
            <div className="mt-3 grid grid-cols-2 gap-3">
              <label className="muted">Depth {depth}<input type="range" min={6} max={22} value={depth} onChange={(e) => setDepth(+e.target.value)} className="w-full accent-rose-500" /></label>
              <label className="muted">Lines {multipv}<input type="range" min={1} max={5} value={multipv} onChange={(e) => setMultipv(+e.target.value)} className="w-full accent-rose-500" /></label>
            </div>
          </div>
        </section>

        <section className="space-y-4">
          {error && <ErrorBox message={error} hint={error.includes('Stockfish') ? 'Install Stockfish and restart the backend (see README).' : undefined} />}
          {loading && <Spinner label="Analysing" />}
          {res && (
            <>
              <div className="card">
                <div className="flex items-center justify-between"><h2 className="text-lg font-semibold">Stockfish</h2><Badge tone="blue">depth {sf?.depth}</Badge></div>
                <p className="mt-1 font-display text-3xl font-bold text-white">{fmtEval(sf?.cp_white, sf?.mate_white)}<span className="ml-2 text-sm font-normal text-mute">White's view · best {sf?.best_san}</span></p>
                <table className="mt-3 w-full text-left text-sm"><thead className="text-mute"><tr><th>Move</th><th>Eval</th><th>Line</th></tr></thead>
                  <tbody>{sf?.candidates.map((c) => <tr key={c.uci} className="border-t border-line"><td className="py-1.5 font-semibold text-white">{c.san}</td><td>{fmtEval(c.cp_white, c.mate_white)}</td><td className="text-zinc-400">{c.pv.join(' ')}</td></tr>)}</tbody></table>
              </div>
              <div className="card">
                <div className="flex items-center justify-between"><h2 className="text-lg font-semibold">Neural network</h2>{nn?.available ? <Badge tone="rose">{nn.latency_ms?.toFixed(1)} ms</Badge> : <Badge tone="amber">unavailable</Badge>}</div>
                {nn?.available ? (
                  <>
                    <p className="mt-1 text-sm text-zinc-300">Value estimate (White): <b className="text-white">{nn.value_white?.toFixed(3)}</b> on a −1…+1 scale</p>
                    <div className="mt-3 space-y-1.5">{nn.top_moves?.map((m) => (
                      <div key={m.uci} className="flex items-center gap-3 text-sm"><span className="w-14 font-semibold text-white">{m.san}</span>
                        <div className="h-2 flex-1 rounded bg-raised"><div className="h-2 rounded bg-rose-500" style={{ width: `${Math.max(2, m.prob * 100)}%` }} /></div><span className="w-14 text-right text-mute">{pct(m.prob)}</span></div>))}</div>
                  </>
                ) : <p className="mt-2 text-sm text-mute">{nn?.error ?? 'Not available.'}</p>}
              </div>
              {res.comparison && (
                <div className="card text-sm">
                  <h2 className="mb-2 text-lg font-semibold">Neural vs Stockfish</h2>
                  <p>{res.comparison.same_top_move ? 'Both pick the same top move.' : res.comparison.neural_top_in_stockfish_top ? "The network's top move is among Stockfish's top lines, but not its first choice." : "The network's top move is not among Stockfish's top lines."}</p>
                  <p className="mt-1 text-mute">Evaluation gap (−1…+1 scale): {res.comparison.value_gap.toFixed(3)}</p>
                </div>
              )}
              <div className="card"><h2 className="mb-1 text-lg font-semibold">Position explanation</h2><p className="text-sm text-zinc-300">{res.explanation}</p></div>
            </>
          )}
          <div className="card"><h2 className="mb-2 text-lg font-semibold">Evaluation graph</h2>
            {chart.length > 1 ? <EvalChart data={chart} current={idx} onSelect={(p) => p < fens.length && setIdx(p)} /> : <p className="muted">Step through or play moves on the board; each analysed position is added to the graph.</p>}</div>
        </section>
      </div>
    </div>
  )
}
