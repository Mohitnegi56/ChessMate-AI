import io

import chess
import chess.pgn
import pytest

from app.chess import rules
from app.core.errors import InvalidFen, InvalidMove


def perft(board, depth):
    if depth == 0:
        return 1
    total = 0
    for m in board.legal_moves:
        board.push(m)
        total += perft(board, depth - 1)
        board.pop()
    return total


def test_fen_parsing_valid_and_startpos_alias():
    assert rules.board_from_fen(chess.STARTING_FEN).fen() == chess.STARTING_FEN
    assert rules.board_from_fen("startpos").fen() == chess.STARTING_FEN


@pytest.mark.parametrize("fen", ["", "not a fen", "8/8/8/8/8/8/8/8 w - - 0 1",
                                 "rnbqkbnr/pppppppp/8/8/8/8/PPPPPPPP/RNBQKBNR w KQkq - 0 1 extra"])
def test_fen_parsing_rejects_garbage(fen):
    with pytest.raises(InvalidFen):
        rules.board_from_fen(fen)


def test_fen_with_both_kings_in_check_is_rejected():
    with pytest.raises(InvalidFen):
        rules.board_from_fen("4k3/8/8/8/8/8/4R3/4K2r w - - 0 1")  # opponent's king attacked while it is not their move


def test_legal_move_generation_perft():
    b = chess.Board()
    assert len(rules.legal_moves(b)) == 20
    assert perft(b, 3) == 8902  # known value from the chess programming wiki


def test_special_moves_are_legal():
    castle = chess.Board("r3k2r/8/8/8/8/8/8/R3K2R w KQkq - 0 1")
    ucis = {m["uci"] for m in rules.legal_moves(castle)}
    assert {"e1g1", "e1c1"} <= ucis
    ep = chess.Board("rnbqkbnr/ppp1p1pp/8/3pPp2/8/8/PPPP1PPP/RNBQKBNR w KQkq f6 0 3")
    assert "e5f6" in {m["uci"] for m in rules.legal_moves(ep)}
    promo = chess.Board("8/P7/8/8/8/8/k6K/8 w - - 0 1")
    assert {"a7a8q", "a7a8r", "a7a8b", "a7a8n"} <= {m["uci"] for m in rules.legal_moves(promo)}


def test_parse_uci_rejects_illegal_and_malformed():
    b = chess.Board()
    assert rules.parse_uci(b, "e2e4") == chess.Move.from_uci("e2e4")
    with pytest.raises(InvalidMove):
        rules.parse_uci(b, "e2e5")
    with pytest.raises(InvalidMove):
        rules.parse_uci(b, "zzzz")


def test_checkmate_and_stalemate_detection():
    fools = chess.Board()
    for san in ("f3", "e5", "g4", "Qh4#"):
        fools.push_san(san)
    info = rules.outcome_info(fools)
    assert info["is_game_over"] and info["result"] == "0-1" and info["termination"] == "checkmate"
    stalemate = chess.Board("7k/5Q2/6K1/8/8/8/8/8 b - - 0 1")
    assert rules.outcome_info(stalemate)["termination"] == "stalemate"


def test_pgn_parsing_round_trip():
    pgn = '[Event "t"]\n[Result "1-0"]\n\n1. e4 e5 2. Nf3 Nc6 3. Bb5 a6 1-0\n'
    game = chess.pgn.read_game(io.StringIO(pgn))
    board = game.board()
    for m in game.mainline_moves():
        board.push(m)
    assert board.fullmove_number == 4 and game.headers["Result"] == "1-0"
    assert board.san(chess.Move.from_uci("b5a4")) == "Ba4"


def test_material_and_phase():
    assert rules.material(chess.Board())["balance"] == 0
    assert rules.game_phase(chess.Board()) == "opening"
    assert rules.game_phase(chess.Board("8/8/4k3/8/8/4K3/4P3/8 w - - 0 1")) == "endgame"
