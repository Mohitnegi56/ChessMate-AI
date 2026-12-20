import { Area, AreaChart, CartesianGrid, ReferenceLine, ResponsiveContainer, Tooltip, XAxis, YAxis } from 'recharts'

export interface EvalPoint { ply: number; cp: number }

export function EvalChart({ data, current, onSelect, height = 180 }: { data: EvalPoint[]; current?: number; onSelect?: (ply: number) => void; height?: number }) {
  return (
    <div style={{ height }} aria-label="Evaluation graph (centipawns, White's point of view)">
      <ResponsiveContainer>
        <AreaChart data={data} onClick={(e) => { if (onSelect && e && typeof e.activeLabel === 'number') onSelect(e.activeLabel) }} margin={{ left: -10, right: 8, top: 6 }}>
          <defs>
            <linearGradient id="evalFill" x1="0" y1="0" x2="0" y2="1">
              <stop offset="0%" stopColor="#3da5e8" stopOpacity={0.55} /><stop offset="50%" stopColor="#3da5e8" stopOpacity={0.05} />
              <stop offset="50%" stopColor="#ff2e88" stopOpacity={0.05} /><stop offset="100%" stopColor="#ff2e88" stopOpacity={0.5} />
            </linearGradient>
          </defs>
          <CartesianGrid stroke="#23262d" vertical={false} />
          <XAxis dataKey="ply" stroke="#8b93a1" fontSize={11} />
          <YAxis stroke="#8b93a1" fontSize={11} domain={[-600, 600]} allowDataOverflow tickFormatter={(v: number) => (v / 100).toFixed(0)} />
          <Tooltip contentStyle={{ background: '#0e0f12', border: '1px solid #23262d', borderRadius: 8 }} formatter={(v: number) => [(v / 100).toFixed(2), 'Eval (White)']} labelFormatter={(l) => `Ply ${l}`} />
          <ReferenceLine y={0} stroke="#8b93a1" />
          {current !== undefined && <ReferenceLine x={current} stroke="#ff2e88" />}
          <Area type="monotone" dataKey="cp" stroke="#3da5e8" strokeWidth={2} fill="url(#evalFill)" isAnimationActive={false} />
        </AreaChart>
      </ResponsiveContainer>
    </div>
  )
}
