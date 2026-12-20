import { Bar, BarChart, CartesianGrid, Legend, Line, LineChart, ResponsiveContainer, Tooltip, XAxis, YAxis } from 'recharts'
import { Badge, Empty, ErrorBox, Spinner, Stat } from '../components/ui'
import { useAsync } from '../hooks/useAsync'
import { api } from '../services/api'
import { pct } from '../services/format'

const tip = { contentStyle: { background: '#0e0f12', border: '1px solid #23262d', borderRadius: 8 } }

export default function ModelPerformance() {
  const metrics = useAsync(() => api.metrics(), [])
  const perf = useAsync(() => api.performance(), [])
  const status = useAsync(() => api.modelStatus(), [])
  const m = metrics.data?.metrics
  const hist = perf.data?.history?.epochs

  return (
    <div className="space-y-6">
      <div className="flex flex-wrap items-center justify-between gap-3"><h1 className="text-3xl font-bold">Model performance</h1>
        {status.data && (status.data.neural.available ? <Badge tone="green">Checkpoint loaded on {status.data.neural.device}</Badge> : <Badge tone="amber">No trained checkpoint</Badge>)}</div>
      {(metrics.error) && <ErrorBox message={metrics.error} />}
      {metrics.loading && <Spinner />}
      {metrics.data && !m && <Empty title="No evaluation results yet">{metrics.data.message} Every number on this page is read from <code>ml/evaluation/metrics.json</code>; nothing is hard-coded.</Empty>}
      {m && (<>
        <div className="grid grid-cols-2 gap-4 lg:grid-cols-4">
          <Stat label="Top-1 accuracy" value={pct(m.test.top1)} tone="blue" /><Stat label="Top-3 accuracy" value={pct(m.test.top3)} tone="blue" />
          <Stat label="Top-5 accuracy" value={pct(m.test.top5)} tone="blue" /><Stat label="Random-move top-1" value={pct(m.test.random_legal_baseline_top1)} />
          <Stat label="Policy loss" value={m.test.policy_loss.toFixed(3)} tone="rose" /><Stat label="Value loss (MSE)" value={m.test.value_loss_mse.toFixed(4)} tone="rose" />
          <Stat label="Latency (mean)" value={`${m.latency.mean_ms.toFixed(1)} ms`} /><Stat label="Parameters" value={`${(m.model.parameters / 1e6).toFixed(2)} M`} />
        </div>
        <div className="grid gap-6 lg:grid-cols-2">
          <div className="card"><h2 className="mb-3 text-lg font-semibold">Top-1 accuracy by game phase</h2>
            <div className="h-56"><ResponsiveContainer><BarChart data={Object.entries(m.by_phase).map(([k, v]) => ({ phase: `${k} (${v.positions})`, top1: +(v.top1 * 100).toFixed(1) }))}>
              <CartesianGrid stroke="#23262d" vertical={false} /><XAxis dataKey="phase" stroke="#8b93a1" fontSize={11} /><YAxis stroke="#8b93a1" fontSize={11} unit="%" /><Tooltip {...tip} /><Bar dataKey="top1" fill="#ff2e88" name="Top-1 %" /></BarChart></ResponsiveContainer></div></div>
          <div className="card text-sm"><h2 className="mb-3 text-lg font-semibold">How this was measured</h2>
            <ul className="space-y-1.5 text-zinc-300">
              <li>Data: {m.dataset.source}; labels from {m.dataset.stockfish} at depth {m.dataset.label_depth}.</li>
              <li>Split ({m.dataset.split_method}): {Object.entries(m.dataset.splits).map(([k, v]) => `${k} ${v}`).join(', ')} positions.</li>
              <li>Accuracy is measured on held-out test games, over legal moves only.</li>
              <li>Latency p95 {m.latency.p95_ms.toFixed(1)} ms on {m.latency.device} over {m.latency.runs} runs.</li>
              {m.notes.map((n) => <li key={n} className="text-mute">{n}</li>)}</ul></div>
        </div>
      </>)}
      {hist && (
        <div className="grid gap-6 lg:grid-cols-2">
          <div className="card"><h2 className="mb-3 text-lg font-semibold">Training and validation loss</h2><div className="h-60"><ResponsiveContainer><LineChart data={hist}>
            <CartesianGrid stroke="#23262d" vertical={false} /><XAxis dataKey="epoch" stroke="#8b93a1" fontSize={11} /><YAxis stroke="#8b93a1" fontSize={11} /><Tooltip {...tip} /><Legend />
            <Line dataKey="train_policy_loss" name="Train policy" stroke="#3da5e8" dot={false} strokeWidth={2} /><Line dataKey="val_policy_loss" name="Val policy" stroke="#ff2e88" dot={false} strokeWidth={2} />
            <Line dataKey="train_value_loss" name="Train value" stroke="#8fcdf5" dot={false} strokeDasharray="4 3" /><Line dataKey="val_value_loss" name="Val value" stroke="#ff9cc7" dot={false} strokeDasharray="4 3" /></LineChart></ResponsiveContainer></div></div>
          <div className="card"><h2 className="mb-3 text-lg font-semibold">Validation accuracy per epoch</h2><div className="h-60"><ResponsiveContainer><LineChart data={hist}>
            <CartesianGrid stroke="#23262d" vertical={false} /><XAxis dataKey="epoch" stroke="#8b93a1" fontSize={11} /><YAxis stroke="#8b93a1" fontSize={11} tickFormatter={(v: number) => `${(v * 100).toFixed(0)}%`} /><Tooltip {...tip} formatter={(v: number) => pct(v)} /><Legend />
            <Line dataKey="val_top1" name="Top-1" stroke="#3da5e8" dot={false} strokeWidth={2} /><Line dataKey="val_top3" name="Top-3" stroke="#ff2e88" dot={false} strokeWidth={2} /></LineChart></ResponsiveContainer></div></div>
        </div>)}
      {perf.data && !hist && <Empty title="No training history yet">{perf.data.message}</Empty>}
    </div>
  )
}
