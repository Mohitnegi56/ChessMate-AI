import { Link } from 'react-router-dom'
import { Board } from '../components/Board'
import { Logo } from '../components/Layout'
import { Empty } from '../components/ui'
import { useAsync } from '../hooks/useAsync'
import { api } from '../services/api'
import { pct } from '../services/format'

const FEN = 'r1bqk1nr/pppp1ppp/2n5/2b1p3/2B1P3/5N2/PPPP1PPP/RNBQK2R w KQkq - 4 4'
// Illustration only: rose = candidate moves a network might propose, blue = the one the engine check keeps.
const ARROWS: [string, string, string][] = [['c2', 'c3', '#ff2e88'], ['b1', 'c3', '#ff2e88'], ['e1', 'g1', '#3da5e8']]

const STEPS = [
  ['Encode', 'The position becomes 19 feature planes seen from the side to move.'],
  ['Propose', 'The network ranks every legal move; the top few become candidates.'],
  ['Check', 'Stockfish searches each candidate and returns an evaluation.'],
  ['Blend', 'A configurable weight combines network probability with engine score, and the best blend is played.'],
]

export default function Landing() {
  const m = useAsync(() => api.metrics(), [])
  const metrics = m.data?.metrics
  return (
    <div className="min-h-screen">
      <header className="mx-auto flex max-w-6xl items-center justify-between px-5 py-5"><Logo />
        <nav className="flex items-center gap-5 text-sm"><Link to="/analysis" className="hover:text-white">Analysis</Link><Link to="/about" className="hover:text-white">About</Link><Link to="/dashboard" className="btn-ghost">Dashboard</Link></nav></header>

      <section className="mx-auto grid max-w-6xl items-center gap-10 px-5 pb-20 pt-8 lg:grid-cols-[1.1fr_0.9fr]">
        <div>
          <h1 className="font-display text-5xl font-extrabold leading-[1.02] sm:text-7xl">A network proposes.<br /><span className="text-cerulean-400">Stockfish</span> checks.</h1>
          <p className="mt-6 max-w-xl text-lg text-zinc-300">Play a chess AI built on a PyTorch model trained on its own Stockfish-labelled data, compare it with the engine move by move, and review every game you finish.</p>
          <div className="mt-8 flex flex-wrap gap-3"><Link to="/play" className="btn-primary px-6 py-3 text-base">Play now</Link><Link to="/analysis" className="btn-ghost px-6 py-3 text-base">Analyze a position</Link></div>
        </div>
        <figure><Board fen={FEN} arrows={ARROWS} draggable={false} />
          <figcaption className="mt-2 text-xs text-mute">Illustration: <span className="text-rose-400">rose</span> arrows are candidate moves from the network, the <span className="text-cerulean-400">blue</span> arrow is the move that survives the engine check.</figcaption></figure>
      </section>

      <section className="border-y border-line bg-panel">
        <div className="mx-auto max-w-6xl px-5 py-16">
          <h2 className="text-3xl font-bold">How a hybrid move is chosen</h2>
          <ol className="mt-8 grid gap-6 md:grid-cols-4">{STEPS.map(([t, d], i) => (
            <li key={t} className="border-l-2 border-rose-500 pl-4"><span className="text-sm text-mute">Step {i + 1}</span><h3 className="text-lg font-semibold">{t}</h3><p className="mt-1 text-sm text-zinc-300">{d}</p></li>))}</ol>
        </div>
      </section>

      <section className="mx-auto max-w-6xl px-5 py-16">
        <h2 className="text-3xl font-bold">Three ways to play</h2>
        <dl className="mt-8 grid gap-8 md:grid-cols-3">
          <div><dt className="text-lg font-semibold text-rose-400">Neural AI</dt><dd className="mt-1 text-sm text-zinc-300">Only the trained network chooses, with its confidence shown. Lower difficulties sample from its top moves.</dd></div>
          <div><dt className="text-lg font-semibold text-cerulean-400">Stockfish</dt><dd className="mt-1 text-sm text-zinc-300">Classic engine search. Difficulty sets Stockfish's skill level, depth and thinking time.</dd></div>
          <div><dt className="text-lg font-semibold text-white">Hybrid AI</dt><dd className="mt-1 text-sm text-zinc-300">The network narrows the options, Stockfish scores them, and a blend picks the move, with an explanation.</dd></div>
        </dl>
      </section>

      <section className="mx-auto max-w-6xl px-5 pb-20">
        <h2 className="text-3xl font-bold">Model performance</h2>
        <div className="mt-6">
          {metrics ? (<>
            <div className="grid grid-cols-2 gap-6 md:grid-cols-4">{([['Top-1', metrics.test.top1], ['Top-3', metrics.test.top3], ['Top-5', metrics.test.top5], ['Random baseline', metrics.test.random_legal_baseline_top1]] as [string, number][]).map(([l, v]) => (
              <div key={l}><div className="font-display text-4xl font-bold text-white">{pct(v)}</div><div className="muted">{l}</div></div>))}</div>
            <p className="muted mt-4">Measured on held-out test games against Stockfish depth-{metrics.dataset.label_depth} labels (legal moves only). <Link to="/model" className="underline">Full report</Link></p></>)
            : <Empty title="No trained model yet">Run the notebooks in <code>ml/notebooks</code>. Real accuracy numbers will appear here automatically; none are shown until they exist.</Empty>}
        </div>
      </section>

      <footer className="border-t border-line py-8 text-center text-sm text-mute">ChessMind AI · PyTorch · Stockfish · FastAPI · React. Labels come from Stockfish at a fixed depth. <Link to="/about" className="underline">Limitations</Link></footer>
    </div>
  )
}
