from __future__ import annotations
from dataclasses import dataclass
from typing import List, Tuple, Dict
from classicalMoves import Board, Piece, Move, Coord, Color

@dataclass
class SuperposedPiece:
    """
    A logical 'quantum' piece that can be in multiple squares with probabilities.
    v1: we’ll assume exactly 2 positions for simplicity.
    """
    base_piece: Piece
    positions: List[Coord]           # e.g. [(2,3), (4,5)]
    probabilities: List[float]       # e.g. [0.5, 0.5]


QuantumState = Dict[int, SuperposedPiece]  # id -> state


def create_quantum_move(board: Board,
                        move: Move,
                        alt_end: Coord,
                        probs: Tuple[float, float],
                        quantum_state: QuantumState,
                        next_qid: int) -> int:
    """
    Turn a classical move into a quantum move:
    - Piece starting at move.start
    - Two possible destinations: move.end and alt_end
    - 'probs' is (p1, p2) for each destination.
    - We remove the piece from the classical board and store it in quantum_state.

    Returns the quantum id used.
    """
    r1, c1 = move.start
    piece = board[r1][c1]
    if piece is None:
        raise ValueError("No piece at starting square for quantum move")

    # Remove from classical board
    board[r1][c1] = None

    qpiece = SuperposedPiece(
        base_piece=piece,
        positions=[move.end, alt_end],
        probabilities=[probs[0], probs[1]],
    )
    quantum_state[next_qid] = qpiece
    return next_qid


def collapse_superpositions(board: Board,
                            quantum_state: QuantumState) -> None:
    """
    Collapse all superposed pieces onto definite squares based on probabilities.
    v1: simple random choice per piece.
    """
    import random

    for qid, qpiece in list(quantum_state.items()):
        positions = qpiece.positions
        probs = qpiece.probabilities

        chosen_pos = random.choices(positions, weights=probs, k=1)[0]

        r, c = chosen_pos
        board[r][c] = qpiece.base_piece

        del quantum_state[qid]
