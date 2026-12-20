import { useState } from 'react'
import { DIFF_OPTIONS, ErrorBox, MODE_OPTIONS, Select } from '../components/ui'
import { useApp } from '../context/AppContext'
import { useAsync } from '../hooks/useAsync'
import { api } from '../services/api'

export default function Settings() {
  const { settings, update, username } = useApp()
  const users = useAsync(() => api.users(), [])
  const [name, setName] = useState('')
  const [err, setErr] = useState<string | null>(null)
  const addUser = async () => {
    setErr(null)
    try { const u = await api.createUser(name.trim()); update({ userId: u.id }); setName(''); users.reload() } catch (e) { setErr((e as Error).message) }
  }
  return (
    <div className="max-w-2xl space-y-6">
      <h1 className="text-3xl font-bold">Settings</h1>
      <div className="card space-y-4"><h2 className="text-lg font-semibold">Game defaults</h2>
        <Select label="AI mode" value={settings.mode} options={MODE_OPTIONS} onChange={(mode) => update({ mode })} />
        <Select label="Difficulty" value={settings.difficulty} options={DIFF_OPTIONS} onChange={(difficulty) => update({ difficulty })} />
        <Select label="Your colour" value={settings.color} options={[{ value: 'white', label: 'White' }, { value: 'black', label: 'Black' }, { value: 'random', label: 'Random' }]} onChange={(color) => update({ color })} />
        <Select label="Clock" value={String(settings.clockMinutes)} options={[{ value: '0', label: 'No clock' }, { value: '5', label: '5 minutes' }, { value: '10', label: '10 minutes' }, { value: '15', label: '15 minutes' }]} onChange={(v) => update({ clockMinutes: Number(v) })} />
      </div>
      <div className="card space-y-4"><h2 className="text-lg font-semibold">Hybrid AI</h2>
        <label className="block"><span className="label">Neural weight: {settings.neuralWeight === null ? 'use difficulty preset' : `${Math.round(settings.neuralWeight * 100)}% network / ${Math.round((1 - settings.neuralWeight) * 100)}% Stockfish`}</span>
          <input type="range" min={0} max={100} value={(settings.neuralWeight ?? 0.5) * 100} onChange={(e) => update({ neuralWeight: +e.target.value / 100 })} className="w-full accent-rose-500" /></label>
        <button className="btn-ghost" onClick={() => update({ neuralWeight: null })}>Use difficulty preset</button>
        <p className="muted">A higher network weight plays more like the trained model; a lower one leans on Stockfish's evaluation of the network's candidate moves.</p>
        <label className="flex items-start gap-3"><input type="checkbox" className="mt-1 accent-rose-500" checked={settings.allowFallback} onChange={(e) => update({ allowFallback: e.target.checked })} />
          <span className="text-sm">Allow a labelled Stockfish fallback when the neural model is not available.<span className="muted block">Off by default: without a trained checkpoint the app shows an error instead of pretending the network is running. A fallback move is always marked as such.</span></span></label>
      </div>
      <div className="card space-y-3"><h2 className="text-lg font-semibold">Player profile</h2>
        {users.data && <Select label={`Active player (now: ${username})`} value={String(settings.userId)} options={users.data.map((u) => ({ value: String(u.id), label: u.username }))} onChange={(v) => update({ userId: Number(v) })} />}
        <div className="flex gap-2"><input className="input" placeholder="New player name" value={name} onChange={(e) => setName(e.target.value)} aria-label="New player name" /><button className="btn-blue" onClick={addUser} disabled={name.trim().length < 2}>Add player</button></div>
        {err && <ErrorBox message={err} />}
      </div>
    </div>
  )
}
