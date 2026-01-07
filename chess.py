import pygame
import random
from typing import Optional, Tuple, List
from classicalMoves import (
    Board,
    Color,
    PieceType,
    Move,
    create_starting_board,
    is_legal_move_basic,
    apply_move,
    clone_board,
    is_in_check,
    has_any_legal_move,
)
from quantumMoves import QuantumState, collapse_superpositions, create_quantum_move
from init import init_pygame, draw_board, TILE_SIZE, BOARD_PIXEL
from startMenu import run_start_menu

Coord = Tuple[int, int]


class Game:
    def __init__(self, collapse_interval_rounds: int) -> None:
        self.board: Board = create_starting_board()
        self.current_player: Color = Color.WHITE
        self.round_number: int = 1
        self.turn_in_round: int = 1

        self.collapse_interval_rounds = collapse_interval_rounds

        self.quantum_state: QuantumState = {}
        self.next_quantum_id: int = 1

        self.selected_square: Optional[Coord] = None
        self.running: bool = True

        self.awaiting_quantum: bool = False
        self.q_start: Optional[Coord] = None
        self.q_first_dest: Optional[Coord] = None

        self.collapse_pending: bool = False
        self.collapse_trigger_time_ms: Optional[int] = None

        self.game_over: bool = False
        self.status_text: str = ""
        self.status_color: Tuple[int, int, int] = (255, 255, 255)

        # Captured pieces
        self.captured_white: List[PieceType] = []
        self.captured_black: List[PieceType] = []

        # Dynamic probabilities for quantum branches this round
        self.round_probs: Tuple[float, float] = self.roll_round_probabilities()

    # ---------- Probabilities ----------

    def roll_round_probabilities(self) -> Tuple[float, float]:
        """
        Roll probabilities for this round, e.g. (0.9, 0.1), (0.7, 0.3), etc.
        We pick from a few discrete options.
        """
        options = [0.5, 0.6, 0.7, 0.8, 0.9]
        p = random.choice(options)
        q = 1.0 - p
        # Randomize which branch gets the higher probability
        if random.random() < 0.5:
            return (p, q)
        else:
            return (q, p)

    # ---------- Input ----------

    def handle_click(self, mouse_pos: Coord) -> None:
        if self.game_over:
            return

        x, y = mouse_pos
        if x >= BOARD_PIXEL:
            return

        row = y // TILE_SIZE
        col = x // TILE_SIZE
        clicked = (row, col)

        if self.awaiting_quantum:
            self.handle_quantum_click(clicked)
        else:
            self.handle_classical_click(clicked)

    # ---------- Pawn vs quantum + normal movement ----------

    def pawn_can_capture_quantum(self, move: Move, player: Color) -> bool:
        r1, c1 = move.start
        r2, c2 = move.end
        piece = self.board[r1][c1]
        if piece is None or piece.color != player or piece.kind != PieceType.PAWN:
            return False

        dr = r2 - r1
        dc = c2 - c1
        direction = -1 if player == Color.WHITE else 1

        if dr != direction or abs(dc) != 1:
            return False

        # Classical board must be empty
        if self.board[r2][c2] is not None:
            return False

        # But a quantum enemy branch must exist there
        for qpiece in self.quantum_state.values():
            if qpiece.base_piece.color == player:
                continue
            if move.end in qpiece.positions:
                return True

        return False

    def capture_quantum_at(self, square: Coord, player: Color) -> None:
        for qid, qpiece in list(self.quantum_state.items()):
            if qpiece.base_piece.color == player:
                continue
            if square in qpiece.positions:
                if qpiece.base_piece.color == Color.WHITE:
                    self.captured_white.append(qpiece.base_piece.kind)
                else:
                    self.captured_black.append(qpiece.base_piece.kind)
                del self.quantum_state[qid]
                break

    def move_leaves_king_in_check(self, move: Move, player: Color) -> bool:
        test_board = clone_board(self.board)
        apply_move(test_board, move)
        return is_in_check(test_board, player)

    def handle_classical_click(self, clicked: Coord) -> None:
        if self.selected_square is None:
            self.selected_square = clicked
            return

        move = Move(start=self.selected_square, end=clicked)
        self.selected_square = None

        normal_legal = is_legal_move_basic(self.board, move, self.current_player)
        special_quantum_capture = self.pawn_can_capture_quantum(move, self.current_player)

        if not (normal_legal or special_quantum_capture):
            return

        if self.move_leaves_king_in_check(move, self.current_player):
            return

        # Classical capture
        target = self.board[move.end[0]][move.end[1]]
        if target is not None:
            if target.color == Color.WHITE:
                self.captured_white.append(target.kind)
            else:
                self.captured_black.append(target.kind)

        # Quantum capture
        if special_quantum_capture:
            self.capture_quantum_at(move.end, self.current_player)

        apply_move(self.board, move)
        self.end_turn()

    # ---------- Quantum move flow ----------

    def handle_quantum_click(self, clicked: Coord) -> None:
        if self.q_start is None:
            piece = self.board[clicked[0]][clicked[1]]
            if piece is None or piece.color != self.current_player:
                return
            self.q_start = clicked
            self.selected_square = clicked
            return

        if self.q_first_dest is None:
            move1 = Move(start=self.q_start, end=clicked)
            if is_legal_move_basic(self.board, move1, self.current_player):
                self.q_first_dest = clicked
                self.selected_square = clicked
            return

        if clicked == self.q_first_dest:
            return

        move2 = Move(start=self.q_start, end=clicked)
        if not is_legal_move_basic(self.board, move2, self.current_player):
            return

        # Use dynamic probabilities for this round
        probs = self.round_probs

        qid = create_quantum_move(
            self.board,
            Move(start=self.q_start, end=self.q_first_dest),
            alt_end=clicked,
            probs=probs,
            quantum_state=self.quantum_state,
            next_qid=self.next_quantum_id,
        )
        self.next_quantum_id = qid + 1

        self.end_turn()
        self.reset_quantum_selection()

    def reset_quantum_selection(self) -> None:
        self.awaiting_quantum = False
        self.q_start = None
        self.q_first_dest = None
        self.selected_square = None

    # ---------- Turn / check / mate / collapse ----------

    def end_turn(self) -> None:
        if self.current_player == Color.WHITE:
            self.current_player = Color.BLACK
            self.turn_in_round = 2
        else:
            self.current_player = Color.WHITE
            self.turn_in_round = 1
            self.round_number += 1

            # New round → new probabilities
            self.round_probs = self.roll_round_probabilities()

            # Only schedule collapse on selected intervals
            if self.round_number % self.collapse_interval_rounds == 0:
                self.collapse_pending = True
                self.collapse_trigger_time_ms = pygame.time.get_ticks() + 1000

        self.update_status()

    def update_status(self) -> None:
        if is_in_check(self.board, self.current_player):
            if not has_any_legal_move(self.board, self.current_player):
                self.game_over = True
                winner = Color.WHITE if self.current_player == Color.BLACK else Color.BLACK
                self.status_text = f"{winner.value.capitalize()} wins by checkmate"
                self.status_color = (255, 255, 255) if winner == Color.WHITE else (0, 0, 0)
            else:
                self.status_text = "Check!"
                self.status_color = (255, 255, 255) if self.current_player == Color.WHITE else (0, 0, 0)
        else:
            if not has_any_legal_move(self.board, self.current_player):
                self.game_over = True
                self.status_text = "Stalemate"
                self.status_color = (200, 200, 200)
            else:
                self.status_text = ""
                self.status_color = (255, 255, 255)

    def process_collapse_timer(self) -> None:
        if not self.collapse_pending or self.collapse_trigger_time_ms is None:
            return
        now = pygame.time.get_ticks()
        if now >= self.collapse_trigger_time_ms:
            collapse_superpositions(self.board, self.quantum_state)
            self.collapse_pending = False
            self.collapse_trigger_time_ms = None

    def get_collapse_ms_remaining(self) -> int:
        if not self.collapse_pending or self.collapse_trigger_time_ms is None:
            return 0
        now = pygame.time.get_ticks()
        return max(0, self.collapse_trigger_time_ms - now)

    def quit(self) -> None:
        self.running = False


def main() -> None:
    # 1) Start menu – choose collapse interval in rounds
    collapse_interval = run_start_menu()

    # 2) Main game window
    screen, font = init_pygame()
    clock = pygame.time.Clock()
    game = Game(collapse_interval_rounds=collapse_interval)

    while game.running:
        for event in pygame.event.get():
            if event.type == pygame.QUIT:
                game.quit()
            elif event.type == pygame.MOUSEBUTTONDOWN and event.button == 1:
                game.handle_click(pygame.mouse.get_pos())
            elif event.type == pygame.KEYDOWN:
                if event.key == pygame.K_q and not game.game_over:
                    if not game.awaiting_quantum:
                        game.awaiting_quantum = True
                        game.q_start = None
                        game.q_first_dest = None
                        game.selected_square = None
                    else:
                        game.reset_quantum_selection()

        game.process_collapse_timer()
        collapse_remaining = game.get_collapse_ms_remaining()

        draw_board(
            screen,
            font,
            game.board,
            game.quantum_state,
            game.selected_square,
            game.awaiting_quantum,
            game.current_player,
            game.round_number,
            len(game.quantum_state),
            collapse_remaining,
            game.status_text,
            game.status_color,
            game.captured_white,
            game.captured_black,
        )

        pygame.display.flip()
        clock.tick(60)

    pygame.quit()


if __name__ == "__main__":
    print("running")
    main()

