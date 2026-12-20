import { motion } from 'framer-motion'
import { fmtEval, whiteShare } from '../services/format'

export function EvalBar({ cp, mate, flipped = false }: { cp: number | null | undefined; mate?: number | null; flipped?: boolean }) {
  const share = whiteShare(cp, mate)
  const label = fmtEval(cp, mate)
  return (
    <div className="relative flex w-7 shrink-0 flex-col overflow-hidden rounded-md border border-line bg-zinc-900" role="img" aria-label={`Evaluation ${label} for White`}>
      <motion.div className={`${flipped ? 'order-2' : 'order-1'} bg-zinc-900`} animate={{ flexGrow: 1 - share }} style={{ flexBasis: 0 }} transition={{ duration: 0.4 }} />
      <motion.div className={`${flipped ? 'order-1' : 'order-2'} bg-zinc-100`} animate={{ flexGrow: share }} style={{ flexBasis: 0 }} transition={{ duration: 0.4 }} />
      <span className={`absolute left-0 right-0 text-center text-[10px] font-semibold ${share >= 0.5 ? 'bottom-1 text-zinc-900' : 'top-1 text-zinc-100'}`}>{label}</span>
    </div>
  )
}
