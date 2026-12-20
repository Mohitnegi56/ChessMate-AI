import { Bar, BarChart, CartesianGrid, Legend, ResponsiveContainer, Tooltip, XAxis, YAxis } from 'recharts'
import { Link } from 'react-router-dom'
import { Badge, Empty, ErrorBox, Spinner, Stat } from '../components/ui'
import { useApp } from '../context/AppContext'
import { useAsync } from '../hooks/useAsync'
import { api } from '../services/api'
import { cap, modeLabel } from '../services/format'

export const OUTCOME_TONE = { win: 'green', loss: 'rose', draw: 'neutral', unfinished: 'amber' } as const

export default function Dashboard() {
  const { settings, username } = useApp()
  const stats = useAsync(() => api.stats(settings.userId), [settings.userId])
  const games = useAsync(() => api.games(settings.userId, 6), [settings.userId])
  const status = useAsync(() => api.modelStatus(), [])
  const s = stats.data
  const chart = s ? Object.entries(s.by_mode).map(([m, v]) => ({ mode: modeLabel(m), Wins: v.win, Draws: v.draw, Losses: v.loss })) : []

  return (
    <div className="space-y-6">
      <div className="flex flex-wrap items-end justify-between gap-3"><h1 className="text-3xl font-bold">Welcome back, {username}</h1>
        <div className="flex gap-2"><Link to="/play" className="btn-primary">Play a game</Link><Link to="/analysis" className="btn-ghost">Analyze a position</Link></div></div>
      {stats.error && <ErrorBox message={stats.error} hint="Is the backend running on port 8001?" />}
      {stats.loading && !s && <Spinner />}
      {s && <div className="grid grid-cols-2 gap-4 lg:grid-cols-4"><Stat label="Games played" value={s.games_played} /><Stat label="Wins" value={s.wins} tone="blue" /><Stat label="Losses" value={s.losses} tone="rose" /><Stat label="Draws" value={s.draws} /></div>}
      <div className="grid gap-6 lg:grid-cols-[1.4fr_1fr]">
        <div className="card">
          <div className="mb-3 flex items-center justify-between"><h2 className="text-lg font-semibold">Recent games</h2><Link to="/history" className="muted underline">All games</Link></div>
          {games.data && games.data.length === 0 && <Empty title="No games yet" action={{ to: '/play', label: 'Play your first game' }}>Finished games appear here and can be reviewed move by move.</Empty>}
          <ul className="divide-y divide-line">{games.data?.map((g) => (
            <li key={g.id}><Link to={`/history/${g.id}`} className="flex items-center justify-between gap-3 py-2.5 hover:text-white">
              <span className="text-sm">{modeLabel(g.ai_mode)} · {cap(g.difficulty)}<span className="muted ml-2">{g.num_plies} plies</span></span>
              <Badge tone={OUTCOME_TONE[g.user_outcome ?? 'unfinished']}>{cap(g.user_outcome ?? 'unfinished')}</Badge></Link></li>))}</ul>
        </div>
        <div className="space-y-6">
          <div className="card"><h2 className="mb-3 text-lg font-semibold">Model status</h2>
            {status.data ? (
              <ul className="space-y-2 text-sm">
                <li className="flex items-center justify-between"><span>Neural network</span>{status.data.neural.available ? <Badge tone="green">Loaded · {status.data.neural.device}</Badge> : <Badge tone="amber">Not trained yet</Badge>}</li>
                <li className="flex items-center justify-between"><span>Stockfish</span>{status.data.stockfish.available ? <Badge tone="green">{status.data.stockfish.version}</Badge> : <Badge tone="rose">Not found</Badge>}</li>
                {!status.data.neural.available && <li className="muted">{status.data.neural.error}</li>}
              </ul>) : status.error ? <p className="muted">{status.error}</p> : <Spinner />}
          </div>
          <div className="card"><h2 className="mb-3 text-lg font-semibold">Results by AI mode</h2>
            {chart.length ? <div className="h-44"><ResponsiveContainer><BarChart data={chart}><CartesianGrid stroke="#23262d" vertical={false} /><XAxis dataKey="mode" stroke="#8b93a1" fontSize={11} /><YAxis allowDecimals={false} stroke="#8b93a1" fontSize={11} />
              <Tooltip contentStyle={{ background: '#0e0f12', border: '1px solid #23262d' }} /><Legend /><Bar dataKey="Wins" fill="#3da5e8" /><Bar dataKey="Draws" fill="#8b93a1" /><Bar dataKey="Losses" fill="#ff2e88" /></BarChart></ResponsiveContainer></div> : <p className="muted">Play games to see how you do against each AI mode.</p>}</div>
        </div>
      </div>
    </div>
  )
}
