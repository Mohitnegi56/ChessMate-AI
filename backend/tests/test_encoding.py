import random

import chess
import numpy as np

from app.ml import encoding as enc


def test_shapes_and_dtype():
    x = enc.encode_board(chess.Board())
    assert x.shape == (enc.NUM_PLANES, 8, 8) and x.dtype == np.float32
    assert x[:12].sum() == 32  # all 32 pieces encoded
    assert x[12:16].min() == 1  # all castling rights present


def test_perspective_symmetry():
    """A colour-swapped, mirrored position must encode identically (except the absolute-colour plane)."""
    b = chess.Board("r1bqkbnr/pppp1ppp/2n5/4p3/4P3/5N2/PPPP1PPP/RNBQKB1R w KQkq - 2 3")
    a, m = enc.encode_board(b), enc.encode_board(b.mirror())
    keep = [i for i in range(enc.NUM_PLANES) if i != 17]
    assert np.array_equal(a[keep], m[keep])
    assert a[17].max() == 1 and m[17].max() == 0


def test_en_passant_plane():
    b = chess.Board("rnbqkbnr/ppp1p1pp/8/3pPp2/8/8/PPPP1PPP/RNBQKBNR w KQkq f6 0 3")
    assert enc.encode_board(b)[16].sum() == 1


def test_move_encoding_round_trip_on_random_games():
    rng = random.Random(7)
    checked = 0
    for _ in range(25):
        b = chess.Board()
        while not b.is_game_over() and b.ply() < 120:
            pairs = enc.legal_move_indices(b)
            assert len({i for i, _ in pairs}) == len(pairs), "two legal moves share an index"
            for idx, move in pairs:
                assert 0 <= idx < enc.POLICY_SIZE
                assert enc.index_to_move(idx, b) == move
                checked += 1
            b.push(rng.choice(pairs)[1])
    assert checked > 5000


def test_underpromotions_round_trip_for_both_colours():
    for fen in ("8/P7/8/8/8/8/k6K/8 w - - 0 1", "8/8/8/8/8/K6k/p7/8 b - - 0 1", "1n6/P7/8/8/8/8/k6K/8 w - - 0 1"):
        b = chess.Board(fen)
        for m in b.legal_moves:
            assert enc.index_to_move(enc.move_to_index(m, b.turn), b) == m


def test_illegal_index_decodes_to_none():
    assert enc.index_to_move(0, chess.Board()) is None
    assert enc.index_to_move(-1, chess.Board()) is None
    assert enc.index_to_move(enc.POLICY_SIZE, chess.Board()) is None


def test_value_mapping_is_monotonic_and_invertible():
    assert enc.cp_to_value(0) == 0 and enc.cp_to_value(10_000) > 0.999 and enc.cp_to_value(-300) < 0
    assert abs(enc.value_to_cp(enc.cp_to_value(150)) - 150) < 1e-6
