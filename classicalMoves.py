from __future__ import annotations
from dataclasses import dataclass
from enum import Enum
from typing import Optional, Tuple, List

Coord = Tuple[int, int]  # (row, col)

class Color(Enum):
    WHITE = "white"
    BLACK = "black"

class PieceType(Enum):
    PAWN = "P"
    KNIGHT = "N"
    BISHOP = "B"
    ROOK = "R"
    QUEEN = "Q"
    KING = "K"

@dataclass
class Piece:
    color: Color
    kind: PieceType

Board = List[List[Optional[Piece]]]

@dataclass
class Move:
    start: Coord
    end: Coord
    promotion: Optional[PieceType] = None


def create_starting_board() -> Board:
    board: Board = [[None for _ in range(8)] for _ in range(8)]

    def place_back_rank(row: int, color: Color):
        order = [
            PieceType.ROOK,
            PieceType.KNIGHT,
            PieceType.BISHOP,
            PieceType.QUEEN,
            PieceType.KING,
            PieceType.BISHOP,
            PieceType.KNIGHT,
            PieceType.ROOK,
        ]
        for col, kind in enumerate(order):
            board[row][col] = Piece(color=color, kind=kind)

    place_back_rank(7, Color.WHITE)
    for col in range(8):
        board[6][col] = Piece(Color.WHITE, PieceType.PAWN)

    place_back_rank(0, Color.BLACK)
    for col in range(8):
        board[1][col] = Piece(Color.BLACK, PieceType.PAWN)

    return board


def in_bounds(square: Coord) -> bool:
    r, c = square
    return 0 <= r < 8 and 0 <= c < 8


def get_piece(board: Board, square: Coord) -> Optional[Piece]:
    r, c = square
    if not in_bounds(square):
        return None
    return board[r][c]


def set_piece(board: Board, square: Coord, piece: Optional[Piece]) -> None:
    r, c = square
    board[r][c] = piece


def _sign(x: int) -> int:
    return (x > 0) - (x < 0)


def _path_is_clear(board: Board, start: Coord, end: Coord) -> bool:
    r1, c1 = start
    r2, c2 = end
    dr = r2 - r1
    dc = c2 - c1

    step_r = _sign(dr)
    step_c = _sign(dc)

    if not ((dr == 0 and dc != 0) or (dc == 0 and dr != 0) or (abs(dr) == abs(dc) and dr != 0)):
        return False

    cur_r = r1 + step_r
    cur_c = c1 + step_c
    while (cur_r, cur_c) != (r2, c2):
        if board[cur_r][cur_c] is not None:
            return False
        cur_r += step_r
        cur_c += step_c
    return True


def is_legal_move_basic(board: Board, move: Move, player: Color) -> bool:
    if not in_bounds(move.start) or not in_bounds(move.end):
        return False
    if move.start == move.end:
        return False

    start_piece = get_piece(board, move.start)
    if start_piece is None or start_piece.color != player:
        return False

    target_piece = get_piece(board, move.end)
    if target_piece is not None and target_piece.color == player:
        return False

    r1, c1 = move.start
    r2, c2 = move.end
    dr = r2 - r1
    dc = c2 - c1
    kind = start_piece.kind

    # Pawn
    if kind == PieceType.PAWN:
        direction = -1 if start_piece.color == Color.WHITE else 1
        start_row = 6 if start_piece.color == Color.WHITE else 1

        if dc == 0 and dr == direction and target_piece is None:
            return True
        if (
            dc == 0
            and dr == 2 * direction
            and r1 == start_row
            and target_piece is None
        ):
            intermediate = (r1 + direction, c1)
            if get_piece(board, intermediate) is None:
                return True
        if abs(dc) == 1 and dr == direction and target_piece is not None:
            return True
        return False

    # Knight
    if kind == PieceType.KNIGHT:
        return (abs(dr), abs(dc)) in {(1, 2), (2, 1)}

    # Bishop
    if kind == PieceType.BISHOP:
        if abs(dr) != abs(dc) or dr == 0:
            return False
        return _path_is_clear(board, move.start, move.end)

    # Rook
    if kind == PieceType.ROOK:
        if not ((dr == 0 and dc != 0) or (dc == 0 and dr != 0)):
            return False
        return _path_is_clear(board, move.start, move.end)

    # Queen
    if kind == PieceType.QUEEN:
        if (dr == 0 and dc == 0):
            return False
        if not (
            (dr == 0 and dc != 0)
            or (dc == 0 and dr != 0)
            or (abs(dr) == abs(dc))
        ):
            return False
        return _path_is_clear(board, move.start, move.end)

    # King
    if kind == PieceType.KING:
        return max(abs(dr), abs(dc)) == 1

    return False


def apply_move(board: Board, move: Move) -> None:
    piece = get_piece(board, move.start)
    set_piece(board, move.start, None)
    if piece is not None and move.promotion is not None:
        piece = Piece(color=piece.color, kind=move.promotion)
    set_piece(board, move.end, piece)


def clone_board(board: Board) -> Board:
    return [[cell for cell in row] for row in board]


def _opponent(color: Color) -> Color:
    return Color.WHITE if color == Color.BLACK else Color.BLACK


def _find_king(board: Board, color: Color) -> Optional[Coord]:
    for r in range(8):
        for c in range(8):
            piece = board[r][c]
            if piece is not None and piece.color == color and piece.kind == PieceType.KING:
                return (r, c)
    return None


def is_square_attacked(board: Board, square: Coord, by_color: Color) -> bool:
    r, c = square

    # Pawns
    direction = -1 if by_color == Color.WHITE else 1
    for dc in (-1, 1):
        pr, pc = r - direction, c - dc
        if in_bounds((pr, pc)):
            p = board[pr][pc]
            if p is not None and p.color == by_color and p.kind == PieceType.PAWN:
                return True

    # Knights
    knight_moves = [(2, 1), (1, 2), (-1, 2), (-2, 1),
                    (-2, -1), (-1, -2), (1, -2), (2, -1)]
    for dr, dc in knight_moves:
        nr, nc = r + dr, c + dc
        if in_bounds((nr, nc)):
            p = board[nr][nc]
            if p is not None and p.color == by_color and p.kind == PieceType.KNIGHT:
                return True

    # Kings
    for dr in (-1, 0, 1):
        for dc in (-1, 0, 1):
            if dr == 0 and dc == 0:
                continue
            nr, nc = r + dr, c + dc
            if in_bounds((nr, nc)):
                p = board[nr][nc]
                if p is not None and p.color == by_color and p.kind == PieceType.KING:
                    return True

    # Sliding: rooks/queens (orthogonal)
    for dr, dc in ((1, 0), (-1, 0), (0, 1), (0, -1)):
        nr, nc = r + dr, c + dc
        while in_bounds((nr, nc)):
            p = board[nr][nc]
            if p is not None:
                if p.color == by_color and p.kind in (PieceType.ROOK, PieceType.QUEEN):
                    return True
                break
            nr += dr
            nc += dc

    # Sliding: bishops/queens (diagonal)
    for dr, dc in ((1, 1), (1, -1), (-1, 1), (-1, -1)):
        nr, nc = r + dr, c + dc
        while in_bounds((nr, nc)):
            p = board[nr][nc]
            if p is not None:
                if p.color == by_color and p.kind in (PieceType.BISHOP, PieceType.QUEEN):
                    return True
                break
            nr += dr
            nc += dc

    return False


def is_in_check(board: Board, color: Color) -> bool:
    king_pos = _find_king(board, color)
    if king_pos is None:
        # No king = treat as "in check" to be safe
        return True
    return is_square_attacked(board, king_pos, _opponent(color))


def has_any_legal_move(board: Board, color: Color) -> bool:
    """
    True if color has at least one move that doesn't leave its own king in check.
    """
    for r1 in range(8):
        for c1 in range(8):
            piece = board[r1][c1]
            if piece is None or piece.color != color:
                continue
            for r2 in range(8):
                for c2 in range(8):
                    move = Move((r1, c1), (r2, c2))
                    if not is_legal_move_basic(board, move, color):
                        continue
                    test_board = clone_board(board)
                    apply_move(test_board, move)
                    if not is_in_check(test_board, color):
                        return True
    return False
