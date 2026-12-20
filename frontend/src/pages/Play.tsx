import { AnimatePresence, motion } from 'framer-motion'
import { Chess, type Square } from 'chess.js'
import { useCallback, useEffect, useMemo, useRef, useState, type CSSProperties } from 'react'
import { Link } from 'react-router-dom'
import { Board, LAST_MOVE, LEGAL_CAPTURE, LEGAL_DOT, SELECTED } from '../components/Board'
import { Badge, DIFF_OPTIONS, ErrorBox, MODE_OPTIONS, Select } from '../components/ui'
import { useApp } from '../context/AppContext'
import { ApiError, api } from '../services/api'
import { cap, fmtEval, fmtDuration, modeLabel, pct } from '../services/format'
import type { PredictResponse } from '../types'

type Phase = 'setup' | 'playing' | 'over'
const GLYPH: Record<string, string> = { p: '♟', n: '♞', b: '♝', r: '♜', q: '♛' }
const START_COUNT: Record<string, number> = { p: 8, n: 2, b: 2, r: 2, q: 1 }
const VALUE: Record<string, number> = { p: 1, n: 3, b: 3, r: 5, q: 9 }

function captured(game: Chess) {
  const have = { w: { p: 0, n: 0, b: 0, r: 0, q: 0 } as Record<string, number>, b: { p: 0, n: 0, b: 0, r: 0, q: 0 } as Record<string, number> }
  for (const row of game.board()) for (const sq of row) if (sq && sq.type !== 'k') have[sq.color][sq.type]++
  const lost = (c: 'w' | 'b') => Object.keys(START_COUNT).flatMap((t) => Array(Math.max(0, START_COUNT[t] - have[c][t])).fill(t))
  const byWhite = lost('b'), byBlack = lost('w')   // pieces captured BY each side
  const score = (a: string[]) => a.reduce((s, t) => s + VALUE[t], 0)
  return { byWhite, byBlack, diff: score(byWhite) - score(byBlack) }
}

function Tray({ pieces, adv }: { pieces: string[]; adv: number }) {
  return <span className="flex h-6 items-center text-lg leading-none text-zinc-300" aria-label="Captured pieces">{pieces.map((t, i) => <span key={i} className="-mr-1">{GLYPH[t]}</span>)}{adv > 0 && <span className="ml-3 text-xs font-semibold text-mute">+{adv}</span>}</span>
}

const clockText = (s: number) => `${Math.floor(Math.max(0, s) / 60)}:${String(Math.floor(Math.max(0, s) % 60)).padStart(2, '0')}`

export default function Play() {
  const { settings } = useApp()
  const game = useRef(new Chess())
  const reqId = useRef(0)
  const saved = useRef(false)
  const startedAt = useRef(0)
  const optsRef = useRef(settings); optsRef.current = settings

  const [phase, setPhase] = useState<Phase>('setup')
  const [mode, setMode] = useState(settings.mode)
  const [difficulty, setDifficulty] = useState(settings.difficulty)
  const [colorPref, setColorPref] = useState(settings.color)
  const [clockMin, setClockMin] = useState(settings.clockMinutes)
  const [player, setPlayer] = useState<'w' | 'b'>('w')
  const [fen, setFen] = useState(game.current.fen())
  const [flipped, setFlipped] = useState(false)
  const [thinking, setThinking] = useState(false)
  const [note, setNote] = useState<PredictResponse | null>(null)
  const [error, setError] = useState<{ msg: string; code?: string } | null>(null)
  const [selected, setSelected] = useState<Square | null>(null)
  const [outcome, setOutcome] = useState<{ result: string; termination: string; text: string } | null>(null)
  const [savedId, setSavedId] = useState<number | null>(null)
  const [clocks, setClocks] = useState({ w: 0, b: 0 })
  const [elapsed, setElapsed] = useState(0)
  const [msg, setMsg] = useState<string | null>(null)

  const history = game.current.history({ verbose: true })
  const last = history[history.length - 1]
  const cap_ = useMemo(() => captured(game.current), [fen])  // eslint-disable-line react-hooks/exhaustive-deps
  const playerWord = player === 'w' ? 'white' : 'black'
  const orientation = (player === 'w') !== flipped ? 'white' : 'black'

  const finish = useCallback((result: string, termination: string, text: string) => {
    reqId.current++; setThinking(false); setPhase('over'); setOutcome({ result, termination, text }); setSelected(null)
    if (saved.current) return
    saved.current = true
    const moves = game.current.history({ verbose: true }).map((m) => m.from + m.to + (m.promotion ?? ''))
    if (!moves.length) return
    api.saveGame({ user_id: optsRef.current.userId, player_color: player === 'w' ? 'white' : 'black', ai_mode: mode, difficulty, moves, result, termination, duration_seconds: Math.round((Date.now() - startedAt.current) / 1000) })
      .then((g) => setSavedId(g.id)).catch((e: Error) => setError({ msg: `The game finished but could not be saved: ${e.message}` }))
  }, [player, mode, difficulty])

  const checkEnd = useCallback((): boolean => {
    const g = game.current
    if (g.isCheckmate()) {
      const whiteWon = g.turn() === 'b'
      finish(whiteWon ? '1-0' : '0-1', 'checkmate', `Checkmate. ${(whiteWon ? 'w' : 'b') === player ? 'You won.' : 'The AI won.'}`); return true
    }
    if (g.isDraw()) {
      const why = g.isStalemate() ? 'stalemate' : g.isInsufficientMaterial() ? 'insufficient_material' : g.isThreefoldRepetition() ? 'threefold_repetition' : 'fifty_move_rule'
      finish('1/2-1/2', why, `Draw by ${why.replace(/_/g, ' ')}.`); return true
    }
    return false
  }, [finish, player])

  const requestAi = useCallback((fenNow: string) => {
    const token = ++reqId.current
    setThinking(true); setError(null)
    const s = optsRef.current
    api.predict(fenNow, { mode, difficulty, allowFallback: s.allowFallback, neuralWeight: s.neuralWeight })
      .then((res) => {
        if (token !== reqId.current) return
        const m = game.current.move({ from: res.move.slice(0, 2) as Square, to: res.move.slice(2, 4) as Square, promotion: res.move[4] })
        setNote(res); setFen(game.current.fen()); setThinking(false)
        if (m) checkEnd()
      })
      .catch((e: ApiError) => { if (token === reqId.current) { setThinking(false); setError({ msg: e.message, code: e.code }) } })
  }, [mode, difficulty, checkEnd])

  const afterPlayerMove = useCallback(() => {
    setFen(game.current.fen()); setSelected(null); setMsg(null)
    if (!checkEnd()) requestAi(game.current.fen())
  }, [checkEnd, requestAi])

  const tryMove = (from: string, to: string): boolean => {
    if (phase !== 'playing' || thinking || game.current.turn() !== player) return false
    const piece = game.current.get(from as Square)
    const promo = piece?.type === 'p' && (to[1] === '8' || to[1] === '1') ? 'q' : undefined
    try { game.current.move({ from: from as Square, to: to as Square, promotion: promo }) } catch { return false }
    afterPlayerMove(); return true
  }

  const start = () => {
    const color = colorPref === 'random' ? (Math.random() < 0.5 ? 'w' : 'b') : colorPref === 'white' ? 'w' : 'b'
    game.current = new Chess(); saved.current = false; reqId.current++
    startedAt.current = Date.now()
    setPlayer(color); setFen(game.current.fen()); setOutcome(null); setSavedId(null); setNote(null); setError(null); setSelected(null); setFlipped(false)
    setClocks({ w: clockMin * 60, b: clockMin * 60 }); setElapsed(0); setPhase('playing'); setMsg(null)
    if (color === 'b') setTimeout(() => requestAi(game.current.fen()), 0)
  }

  // clocks
  useEffect(() => {
    if (phase !== 'playing') return
    const id = setInterval(() => {
      setElapsed(Math.round((Date.now() - startedAt.current) / 1000))
      if (clockMin === 0) return
      const turn = game.current.turn()
      setClocks((c) => {
        const next = { ...c, [turn]: c[turn] - 0.25 }
        if (next[turn] <= 0) { setTimeout(() => finish(turn === 'w' ? '0-1' : '1-0', 'timeout', `${turn === player ? 'You ran' : 'The AI ran'} out of time.`), 0) }
        return next
      })
    }, 250)
    return () => clearInterval(id)
  }, [phase, clockMin, finish, player])

  const undo = () => {
    if (phase !== 'playing') return
    reqId.current++; setThinking(false); setError(null)
    const g = game.current
    if (!g.history().length) return
    do { g.undo() } while (g.turn() !== player && g.history().length > 0)
    setFen(g.fen()); setSelected(null); setNote(null)
    if (g.turn() !== player) requestAi(g.fen())
  }

  const offerDraw = async () => {
    setMsg('Asking the engine…')
    try {
      const ev = await api.evaluate(game.current.fen())
      const white = ev.stockfish?.cp_white ?? (ev.neural?.value_white !== undefined ? ev.neural.value_white * 400 : null)
      if (white === null) { setMsg('The AI could not evaluate the position, so it declines the draw.'); return }
      const aiCp = player === 'w' ? -white : white
      if (aiCp <= 30) finish('1/2-1/2', 'draw_agreement', 'Draw agreed.')
      else setMsg(`The AI declines the draw (it rates its position ${fmtEval(aiCp)}).`)
    } catch (e) { setMsg(`Draw declined: ${(e as Error).message}`) }
  }

  const squareStyles = useMemo(() => {
    const s: Record<string, CSSProperties> = {}
    if (last) { s[last.from] = LAST_MOVE; s[last.to] = LAST_MOVE }
    if (selected) {
      s[selected] = SELECTED
      for (const m of game.current.moves({ square: selected, verbose: true })) s[m.to] = m.captured || m.flags.includes('e') ? LEGAL_CAPTURE : LEGAL_DOT
    }
    return s
  }, [fen, selected])  // eslint-disable-line react-hooks/exhaustive-deps

  const onSquareClick = (sq: string) => {
    if (phase !== 'playing' || thinking || game.current.turn() !== player) return
    if (selected && sq !== selected && tryMove(selected, sq)) return
    const p = game.current.get(sq as Square)
    setSelected(p && p.color === player ? (sq as Square) : null)
  }

  const pairs: { n: number; w?: string; b?: string }[] = []
  history.forEach((m, i) => { if (i % 2 === 0) pairs.push({ n: i / 2 + 1, w: m.san }); else pairs[pairs.length - 1].b = m.san })
  const pgn = game.current.pgn()
  const download = () => { const a = document.createElement('a'); a.href = URL.createObjectURL(new Blob([pgn], { type: 'text/plain' })); a.download = 'chessmind_game.pgn'; a.click() }
  const topSide = orientation === 'white' ? 'b' : 'w', bottomSide = orientation === 'white' ? 'w' : 'b'
  const who = (c: 'w' | 'b') => (c === player ? 'You' : `${modeLabel(mode)} · ${cap(difficulty)}`)
  const row = (c: 'w' | 'b') => (
    <div className="flex items-center justify-between py-2">
      <div className="flex items-center gap-3"><span className={`h-3 w-3 rounded-full border border-zinc-500 ${c === 'w' ? 'bg-zinc-100' : 'bg-zinc-900'}`} /><span className="text-sm font-medium text-white">{who(c)}</span>
        <Tray pieces={c === 'w' ? cap_.byWhite : cap_.byBlack} adv={c === 'w' ? Math.max(0, cap_.diff) : Math.max(0, -cap_.diff)} /></div>
      <span className={`rounded-md border px-3 py-1 font-display text-lg font-bold ${phase === 'playing' && game.current.turn() === c ? 'border-rose-500 text-white' : 'border-line text-mute'}`}>{clockMin ? clockText(clocks[c]) : fmtDuration(elapsed)}</span>
    </div>)

  return (
    <div className="grid gap-6 lg:grid-cols-[minmax(0,640px)_1fr]">
      <section aria-label="Chessboard">
        {row(topSide)}
        <Board fen={fen} orientation={orientation} onDrop={(f, t) => tryMove(f, t)} onSquareClick={onSquareClick} onDragBegin={(_, sq) => { if (phase === 'playing' && !thinking && game.current.turn() === player) setSelected(sq as Square) }}
          squareStyles={squareStyles} draggable={phase === 'playing' && !thinking} />
        {row(bottomSide)}
      </section>

      <section className="space-y-4">
        {phase === 'setup' && (
          <div className="card space-y-4">
            <h1 className="text-2xl font-bold">New game</h1>
            <Select label="AI mode" value={mode} options={MODE_OPTIONS} onChange={setMode} />
            <Select label="Difficulty" value={difficulty} options={DIFF_OPTIONS} onChange={setDifficulty} />
            <div className="grid grid-cols-2 gap-3">
              <Select label="You play" value={colorPref} options={[{ value: 'white', label: 'White' }, { value: 'black', label: 'Black' }, { value: 'random', label: 'Random' }]} onChange={setColorPref} />
              <Select label="Clock" value={String(clockMin)} options={[{ value: '0', label: 'No clock' }, { value: '5', label: '5 min' }, { value: '10', label: '10 min' }, { value: '15', label: '15 min' }]} onChange={(v) => setClockMin(Number(v))} />
            </div>
            <p className="muted">Difficulty changes real settings: Stockfish skill level and search depth, the network's sampling temperature, and the blend between network and engine in hybrid mode.</p>
            <button className="btn-primary w-full" onClick={start}>Start game</button>
          </div>
        )}

        {phase !== 'setup' && (
          <div className="card space-y-3">
            <div className="flex flex-wrap items-center gap-2"><Badge tone="blue">{modeLabel(mode)}</Badge><Badge>{cap(difficulty)}</Badge><Badge tone="rose">You: {playerWord}</Badge></div>
            <div aria-live="polite" className="min-h-6 text-sm">
              <AnimatePresence mode="wait">
                {thinking ? <motion.span key="t" initial={{ opacity: 0 }} animate={{ opacity: 1 }} exit={{ opacity: 0 }} className="flex items-center gap-2 text-cerulean-300"><span className="h-2 w-2 animate-pulse rounded-full bg-cerulean-400" />AI is thinking…</motion.span>
                  : phase === 'over' ? <span key="o" className="font-semibold text-white">{outcome?.text}</span>
                  : <span key="y" className="text-zinc-300">{game.current.turn() === player ? (game.current.inCheck() ? 'Your move — you are in check.' : 'Your move.') : 'Waiting for the AI.'}</span>}
              </AnimatePresence>
            </div>
            {error && <ErrorBox message={error.msg} hint={error.code === 'neural_unavailable' ? <>Train the model with the notebooks, or enable the labelled Stockfish fallback in <Link className="underline" to="/settings">Settings</Link>.</> : error.code === 'stockfish_unavailable' ? 'Install Stockfish (see README) and restart the backend.' : undefined} />}
            {error && phase === 'playing' && game.current.turn() !== player && <button className="btn-ghost" onClick={() => requestAi(game.current.fen())}>Retry AI move</button>}
            {msg && <p className="text-sm text-zinc-300">{msg}</p>}
            <div className="grid grid-cols-3 gap-2">
              <button className="btn-ghost" onClick={undo} disabled={phase !== 'playing' || !history.length}>Undo</button>
              <button className="btn-ghost" onClick={() => setFlipped((f) => !f)}>Flip board</button>
              <button className="btn-ghost" onClick={offerDraw} disabled={phase !== 'playing' || thinking}>Offer draw</button>
              <button className="btn-ghost" onClick={() => finish(player === 'w' ? '0-1' : '1-0', 'resignation', 'You resigned.')} disabled={phase !== 'playing'}>Resign</button>
              <button className="btn-ghost" onClick={() => { setPhase('setup'); game.current = new Chess(); setFen(game.current.fen()); reqId.current++; setThinking(false) }}>New game</button>
              <button className="btn-ghost" onClick={download} disabled={!history.length}>Export PGN</button>
            </div>
            {phase === 'over' && savedId && <Link to={`/history/${savedId}`} className="btn-blue w-full">Review this game</Link>}
          </div>
        )}

        {phase !== 'setup' && note && (
          <div className="card space-y-2">
            <h2 className="text-base font-semibold">Last AI move: {note.san}</h2>
            {note.fallback && <Badge tone="amber">Fallback: Stockfish was used because the neural model is unavailable</Badge>}
            <p className="text-sm text-zinc-300">{note.explanation}</p>
            <div className="flex flex-wrap gap-3 text-xs text-mute">
              {note.confidence !== null && <span>Network confidence {pct(note.confidence)}</span>}
              {note.eval_cp_white !== null && <span>Eval (White) {fmtEval(note.eval_cp_white, note.mate_white)}</span>}
              {note.depth && <span>Depth {note.depth}</span>}
            </div>
            {note.candidates.length > 1 && note.mode_used === 'hybrid' && (
              <table className="w-full text-left text-xs"><thead className="text-mute"><tr><th className="py-1">Candidate</th><th>Network</th><th>Stockfish</th><th>Blend</th></tr></thead>
                <tbody>{note.candidates.map((c) => <tr key={c.uci} className={c.san === note.san ? 'text-rose-300' : ''}><td className="py-0.5">{c.san}</td><td>{pct(c.neural_prob)}</td><td>{fmtEval(c.stockfish_cp, c.stockfish_mate)}</td><td>{c.combined_score?.toFixed(3)}</td></tr>)}</tbody></table>)}
          </div>
        )}

        {phase !== 'setup' && (
          <div className="card">
            <h2 className="mb-2 text-base font-semibold">Moves</h2>
            <div className="max-h-48 overflow-y-auto text-sm">
              {pairs.length === 0 ? <p className="muted">No moves yet.</p> : (
                <ol className="grid grid-cols-[2rem_1fr_1fr] gap-x-2 gap-y-0.5">{pairs.map((p) => <li key={p.n} className="contents"><span className="text-mute">{p.n}.</span><span className="text-white">{p.w}</span><span className="text-white">{p.b ?? ''}</span></li>)}</ol>)}
            </div>
            <label className="label mt-4" htmlFor="fen">FEN</label>
            <div className="flex gap-2"><input id="fen" readOnly className="input text-xs" value={fen} /><button className="btn-ghost" onClick={() => navigator.clipboard?.writeText(fen)}>Copy</button></div>
          </div>
        )}
      </section>
    </div>
  )
}
