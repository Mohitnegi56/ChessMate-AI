import { Chessboard } from 'react-chessboard'
import type { CSSProperties } from 'react'

type Arrow = [string, string, string?]
interface Props {
  fen: string
  orientation?: 'white' | 'black'
  onDrop?: (from: string, to: string, piece: string) => boolean
  onSquareClick?: (sq: string) => void
  onDragBegin?: (piece: string, sq: string) => void
  squareStyles?: Record<string, CSSProperties>
  arrows?: Arrow[]
  draggable?: boolean
}

/** Shared board look: cerulean dark squares, pale light squares, neon-rose highlights. */
export function Board({ fen, orientation = 'white', onDrop, onSquareClick, onDragBegin, squareStyles, arrows, draggable = true }: Props) {
  return (
    <div className="w-full overflow-hidden rounded-lg shadow-board">
      <Chessboard
        id="chessmind-board"
        position={fen}
        boardOrientation={orientation}
        onPieceDrop={onDrop ? (s, t, p) => onDrop(s, t, p) : undefined}
        onSquareClick={onSquareClick}
        onPieceDragBegin={onDragBegin}
        arePiecesDraggable={draggable}
        customSquareStyles={squareStyles}
        customArrows={arrows as never}
        customDarkSquareStyle={{ backgroundColor: '#2b6a9b' }}
        customLightSquareStyle={{ backgroundColor: '#d3e3f1' }}
        animationDuration={180}
      />
    </div>
  )
}

export const LAST_MOVE: CSSProperties = { background: 'rgba(255,46,136,0.45)' }
export const SELECTED: CSSProperties = { background: 'rgba(255,46,136,0.6)' }
export const LEGAL_DOT: CSSProperties = { background: 'radial-gradient(circle, rgba(5,5,6,0.45) 22%, transparent 24%)' }
export const LEGAL_CAPTURE: CSSProperties = { background: 'radial-gradient(circle, transparent 58%, rgba(255,46,136,0.7) 60%)' }
