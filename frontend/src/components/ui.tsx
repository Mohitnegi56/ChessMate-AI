import type { ReactNode } from 'react'
import { Link } from 'react-router-dom'

export function Stat({ label, value, tone }: { label: string; value: ReactNode; tone?: 'blue' | 'rose' }) {
  return (
    <div className="card">
      <div className="muted">{label}</div>
      <div className={`mt-1 font-display text-3xl font-bold ${tone === 'rose' ? 'text-rose-400' : tone === 'blue' ? 'text-cerulean-400' : 'text-white'}`}>{value}</div>
    </div>
  )
}

export function Badge({ children, tone = 'neutral' }: { children: ReactNode; tone?: 'neutral' | 'blue' | 'rose' | 'green' | 'amber' }) {
  const t = { neutral: 'border-line text-zinc-300', blue: 'border-cerulean-600 bg-cerulean-900 text-cerulean-300', rose: 'border-rose-600 bg-rose-900 text-rose-300',
    green: 'border-emerald-700 bg-emerald-950 text-emerald-300', amber: 'border-amber-700 bg-amber-950 text-amber-300' }[tone]
  return <span className={`inline-block rounded-md border px-2 py-0.5 text-xs font-medium ${t}`}>{children}</span>
}

export function Spinner({ label = 'Loading' }: { label?: string }) {
  return <div role="status" className="flex items-center gap-2 text-sm text-mute"><span className="h-4 w-4 animate-spin rounded-full border-2 border-line border-t-rose-500" />{label}…</div>
}

export function ErrorBox({ message, hint }: { message: string; hint?: ReactNode }) {
  return (
    <div role="alert" className="rounded-lg border border-rose-700 bg-rose-900/40 p-4 text-sm">
      <p className="font-medium text-rose-300">{message}</p>
      {hint && <p className="mt-1 text-zinc-300">{hint}</p>}
    </div>
  )
}

export function Empty({ title, children, action }: { title: string; children?: ReactNode; action?: { to: string; label: string } }) {
  return (
    <div className="rounded-xl border border-dashed border-line p-8 text-center">
      <h3 className="text-lg font-semibold">{title}</h3>
      {children && <div className="mx-auto mt-2 max-w-md text-sm text-mute">{children}</div>}
      {action && <Link to={action.to} className="btn-primary mt-4">{action.label}</Link>}
    </div>
  )
}

export function Select<T extends string>({ label, value, options, onChange }: { label: string; value: T; options: { value: T; label: string }[]; onChange: (v: T) => void }) {
  return (
    <label className="block">
      <span className="label">{label}</span>
      <select className="input" value={value} onChange={(e) => onChange(e.target.value as T)}>
        {options.map((o) => <option key={o.value} value={o.value}>{o.label}</option>)}
      </select>
    </label>
  )
}

export const MODE_OPTIONS = [{ value: 'neural' as const, label: 'Neural AI (network only)' }, { value: 'stockfish' as const, label: 'Stockfish' }, { value: 'hybrid' as const, label: 'Hybrid AI (network + Stockfish)' }]
export const DIFF_OPTIONS = (['beginner', 'easy', 'medium', 'hard', 'expert'] as const).map((d) => ({ value: d, label: d[0].toUpperCase() + d.slice(1) }))
