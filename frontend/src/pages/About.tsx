const LIMITS = [
  'Training labels are Stockfish decisions at a fixed search depth. The network learns to imitate that engine; it has not discovered chess strategy on its own.',
  'The dataset is small (tens of thousands of self-generated positions), so the network is a modest policy/value model, not a strong standalone player.',
  'Hybrid scoring is a hand-tuned blend of network probability and Stockfish evaluation. The weights are not learned and the tuning is heuristic.',
  'Game review is an engine-based approximation using win-probability loss thresholds. It has not been validated against human annotators and varies with search depth.',
  'Draw offers are accepted when Stockfish (or the network, if Stockfish is missing) rates the AI side as not better than about +0.30.',
]
export default function About() {
  return (
    <div className="max-w-3xl space-y-6">
      <h1 className="text-3xl font-bold">About ChessMind AI</h1>
      <p className="text-zinc-300">ChessMind AI is a portfolio project that combines a custom-trained PyTorch network with the Stockfish engine. You can play against the network alone, Stockfish alone, or a hybrid in which the network proposes candidate moves and Stockfish checks them.</p>
      <div className="card"><h2 className="mb-2 text-lg font-semibold">How the pieces fit</h2>
        <ul className="list-disc space-y-1.5 pl-5 text-sm text-zinc-300">
          <li><b className="text-white">Data:</b> positions are generated locally (random games, random openings, Stockfish self-play, reduced-material variants) and labelled by Stockfish. No external chess dataset is used.</li>
          <li><b className="text-white">Model:</b> a residual CNN on 19 board planes with a 4168-way policy head and a tanh value head, trained with mixed precision on GPU when available.</li>
          <li><b className="text-white">Backend:</b> FastAPI with python-chess for rules, SQLAlchemy and PostgreSQL for games, users and analysis.</li>
          <li><b className="text-white">Frontend:</b> React, TypeScript, Tailwind, chess.js and react-chessboard.</li></ul></div>
      <div className="card"><h2 className="mb-2 text-lg font-semibold">Known limitations</h2><ul className="list-disc space-y-2 pl-5 text-sm text-zinc-300">{LIMITS.map((l) => <li key={l}>{l}</li>)}</ul></div>
    </div>
  )
}
