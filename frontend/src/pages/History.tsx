import { Link } from 'react-router-dom'
import { Badge, Empty, ErrorBox, Spinner } from '../components/ui'
import { useApp } from '../context/AppContext'
import { useAsync } from '../hooks/useAsync'
import { api } from '../services/api'
import { cap, fmtDuration, modeLabel } from '../services/format'
import { OUTCOME_TONE } from './Dashboard'

export default function History() {
  const { settings } = useApp()
  const { data, error, loading } = useAsync(() => api.games(settings.userId, 200), [settings.userId])
  return (
    <div className="space-y-4">
      <h1 className="text-3xl font-bold">Game history</h1>
      {error && <ErrorBox message={error} />}
      {loading && <Spinner />}
      {data && data.length === 0 && <Empty title="No saved games" action={{ to: '/play', label: 'Start a game' }}>Games are saved automatically when they finish.</Empty>}
      {data && data.length > 0 && (
        <div className="card overflow-x-auto p-0">
          <table className="w-full text-left text-sm"><thead className="border-b border-line text-mute"><tr><th className="p-3">Date</th><th>Opponent</th><th>You</th><th>Result</th><th>How it ended</th><th>Plies</th><th>Time</th><th /></tr></thead>
            <tbody>{data.map((g) => (
              <tr key={g.id} className="border-b border-line last:border-0 hover:bg-raised">
                <td className="p-3">{new Date(g.created_at).toLocaleString()}</td><td>{modeLabel(g.ai_mode)} · {cap(g.difficulty)}</td><td>{cap(g.player_color)}</td>
                <td><Badge tone={OUTCOME_TONE[g.user_outcome ?? 'unfinished']}>{cap(g.user_outcome ?? 'unfinished')}</Badge> <span className="muted">{g.result}</span></td>
                <td>{(g.termination ?? '').replace(/_/g, ' ')}</td><td>{g.num_plies}</td><td>{fmtDuration(g.duration_seconds)}</td>
                <td className="pr-3 text-right"><Link className="font-semibold text-cerulean-400 hover:underline" to={`/history/${g.id}`}>Review</Link></td></tr>))}</tbody></table>
        </div>)}
    </div>
  )
}
