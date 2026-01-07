import pygame
from typing import Optional, Tuple, Dict, List
from classicalMoves import Board, Piece, Color, PieceType, Coord
from quantumMoves import QuantumState
from spriteSheet import load_sprite_sheet

TILE_SIZE = 80
BOARD_SIZE = 8
BOARD_PIXEL = TILE_SIZE * BOARD_SIZE

HUD_WIDTH = 320
WINDOW_WIDTH = BOARD_PIXEL + HUD_WIDTH
WINDOW_HEIGHT = BOARD_PIXEL

# Map PieceType to letter in sprite sheet
PIECE_LETTERS = {
    PieceType.KING:   "K",
    PieceType.QUEEN:  "Q",
    PieceType.BISHOP: "B",
    PieceType.KNIGHT: "N",
    PieceType.ROOK:   "R",
    PieceType.PAWN:   "P",
}

# Base sprites from sprite sheet
SPRITES: Dict[Tuple[str, str], pygame.Surface] = {}
# Pre-colored, filled sprites: (kind, color_key, letter) -> Surface
# kind = "classical" or "quantum"; color_key = "white"/"black"
COLORED_SPRITES: Dict[Tuple[str, str, str], pygame.Surface] = {}


def _recolor_and_fill_surface(base: pygame.Surface, color: Tuple[int, int, int]) -> pygame.Surface:
    """
    Build a filled silhouette from an outline sprite using a mask outline.

    Steps:
      - Create a pygame.Mask from the sprite's alpha channel
      - Get the mask's outline (a polygon around the piece)
      - Draw a filled polygon in the requested color

    This avoids row-based artifacts (like the bishop's horizontal line).
    """
    # Make sure we have alpha
    base = base.convert_alpha()

    # Build mask from non-transparent pixels
    mask = pygame.mask.from_surface(base)
    outline = mask.outline()

    # If for some reason the mask is empty, just return the original
    if not outline:
        return base.copy()

    # New empty surface, fully transparent
    surf = pygame.Surface(base.get_size(), pygame.SRCALPHA)

    # Draw filled polygon using the outline
    # Ensure the polygon is closed by appending the first point
    pygame.draw.polygon(surf, color + (255,), outline + [outline[0]])

    return surf


def init_pygame() -> Tuple[pygame.Surface, pygame.font.Font]:
    pygame.init()
    screen = pygame.display.set_mode((WINDOW_WIDTH, WINDOW_HEIGHT))
    pygame.display.set_caption("Quantum Chess v1")
    font = pygame.font.SysFont("consolas", 32, bold=True)

    global SPRITES, COLORED_SPRITES
    # Your transparent outline sprite sheet (2x6)
    SPRITES = load_sprite_sheet("spriteSheet.png")
    COLORED_SPRITES = {}

    # Pre-generate colored, filled sprites
    for color_key in ["white", "black"]:
        for letter in ["K", "Q", "B", "N", "R", "P"]:
            base = SPRITES[(color_key, letter)]

            # Classical: fully filled white or fully filled black
            classical_color = (255, 255, 255) if color_key == "white" else (0, 0, 0)
            COLORED_SPRITES[("classical", color_key, letter)] = _recolor_and_fill_surface(
                base, classical_color
            )

            # Quantum: fully filled yellow (white side) or blue (black side)
            quantum_color = (255, 255, 0) if color_key == "white" else (0, 0, 255)
            COLORED_SPRITES[("quantum", color_key, letter)] = _recolor_and_fill_surface(
                base, quantum_color
            )

    return screen, font


def draw_board(
    screen: pygame.Surface,
    font: pygame.font.Font,
    board: Board,
    quantum_state: QuantumState,
    selected: Optional[Coord],
    quantum_mode: bool,
    current_player: Color,
    round_number: int,
    branch_count: int,
    collapse_ms_remaining: int,
    status_text: str,
    status_color: Tuple[int, int, int],
    captured_white: List[PieceType],
    captured_black: List[PieceType],
) -> None:
    light = (240, 217, 181)
    dark = (181, 136, 99)
    classical_highlight = (186, 202, 68)
    quantum_highlight = (160, 32, 240)

    # Draw squares
    for row in range(BOARD_SIZE):
        for col in range(BOARD_SIZE):
            square_color = light if (row + col) % 2 == 0 else dark
            if selected == (row, col):
                square_color = quantum_highlight if quantum_mode else classical_highlight

            rect = pygame.Rect(col * TILE_SIZE, row * TILE_SIZE, TILE_SIZE, TILE_SIZE)
            pygame.draw.rect(screen, square_color, rect)

    # Pieces (classical + quantum, including overlaps)
    draw_all_pieces(screen, board, quantum_state)

    # HUD + captured pieces
    draw_hud(
        screen,
        font,
        current_player,
        quantum_mode,
        round_number,
        branch_count,
        collapse_ms_remaining,
        status_text,
        status_color,
        captured_white,
        captured_black,
    )


def draw_all_pieces(
    screen: pygame.Surface,
    board: Board,
    quantum_state: QuantumState,
) -> None:
    # (row,col) -> list[(kind, Piece)] where kind is "classical" or "quantum"
    entries: Dict[Coord, List[Tuple[str, Piece]]] = {}

    for r in range(BOARD_SIZE):
        for c in range(BOARD_SIZE):
            piece = board[r][c]
            if piece is not None:
                entries.setdefault((r, c), []).append(("classical", piece))

    for qpiece in quantum_state.values():
        for pos in qpiece.positions:
            r, c = pos
            entries.setdefault((r, c), []).append(("quantum", qpiece.base_piece))

    for (r, c), plist in entries.items():
        rect = pygame.Rect(c * TILE_SIZE, r * TILE_SIZE, TILE_SIZE, TILE_SIZE)
        center_x, center_y = rect.center

        if len(plist) == 1:
            kind, piece = plist[0]
            sprite = get_colored_sprite(kind, piece)
            draw_piece_sprite(screen, sprite, (center_x, center_y), scale=1.0)
        else:
            # Up to 2 pieces, shrunk and offset
            for idx, (kind, piece) in enumerate(plist[:2]):
                sprite = get_colored_sprite(kind, piece)
                offset_x = (-1 if idx == 0 else 1) * int(TILE_SIZE * 0.15)
                offset_y = int(TILE_SIZE * 0.12) if piece.color == Color.WHITE else -int(
                    TILE_SIZE * 0.12
                )
                px = center_x + offset_x
                py = center_y + offset_y
                draw_piece_sprite(screen, sprite, (px, py), scale=0.75)


def get_colored_sprite(kind: str, piece: Piece) -> pygame.Surface:
    letter = PIECE_LETTERS[piece.kind]
    color_key = piece.color.value  # "white" or "black"
    return COLORED_SPRITES[(kind, color_key, letter)]


def draw_piece_sprite(
    screen: pygame.Surface,
    sprite: pygame.Surface,
    center: Tuple[int, int],
    scale: float = 1.0,
) -> None:
    surf = sprite
    if scale != 1.0:
        w, h = surf.get_size()
        surf = pygame.transform.smoothscale(surf, (int(w * scale), int(h * scale)))
    rect = surf.get_rect(center=center)
    screen.blit(surf, rect)


def draw_hud(
    screen: pygame.Surface,
    font: pygame.font.Font,
    current_player: Color,
    quantum_mode: bool,
    round_number: int,
    branch_count: int,
    collapse_ms_remaining: int,
    status_text: str,
    status_color: Tuple[int, int, int],
    captured_white: List[PieceType],
    captured_black: List[PieceType],
) -> None:
    hud_bg = (50, 50, 50)
    hud_rect = pygame.Rect(BOARD_PIXEL, 0, HUD_WIDTH, WINDOW_HEIGHT)
    pygame.draw.rect(screen, hud_bg, hud_rect)

    turn_text = "Turn: White" if current_player == Color.WHITE else "Turn: Black"
    turn_color = (255, 255, 255) if current_player == Color.WHITE else (0, 0, 0)

    mode_text = "Mode: Quantum" if quantum_mode else "Mode: Classical"
    mode_color = (160, 32, 240) if quantum_mode else (0, 200, 0)

    round_text = f"Round: {round_number}"
    branch_text = f"Quantum pieces: {branch_count}"

    if collapse_ms_remaining > 0:
        seconds = collapse_ms_remaining / 1000.0
        collapse_text = f"Collapse in: {seconds:.1f}s"
        collapse_color = (255, 165, 0)
    else:
        collapse_text = "Collapse: none"
        collapse_color = (200, 200, 200)

    turn_surf = font.render(turn_text, True, turn_color)
    mode_surf = font.render(mode_text, True, mode_color)
    round_surf = font.render(round_text, True, (255, 255, 255))
    branch_surf = font.render(branch_text, True, (0, 200, 200))
    collapse_surf = font.render(collapse_text, True, collapse_color)

    x0 = BOARD_PIXEL + 10
    y = 20
    screen.blit(turn_surf, (x0, y)); y += 50
    screen.blit(mode_surf, (x0, y)); y += 50
    screen.blit(round_surf, (x0, y)); y += 50
    screen.blit(branch_surf, (x0, y)); y += 50
    screen.blit(collapse_surf, (x0, y)); y += 50

    # Status (check / mate / stalemate)
    if status_text:
        status_surf = font.render(status_text, True, status_color)
        screen.blit(status_surf, (x0, y))
        y += 50

    # Captured pieces boxes
    box_w = HUD_WIDTH - 20
    box_h = 70
    box_x = BOARD_PIXEL + 10

    # Captured White
    cw_y = y + 10
    pygame.draw.rect(screen, (30, 30, 30), pygame.Rect(box_x, cw_y, box_w, box_h), border_radius=8)
    cw_label = font.render("Captured White", True, (255, 255, 255))
    screen.blit(cw_label, (box_x + 5, cw_y + 5))
    draw_captured_row(screen, captured_white, Color.WHITE, (box_x + 5, cw_y + 38))

    # Captured Black
    cb_y = cw_y + box_h + 15
    pygame.draw.rect(screen, (30, 30, 30), pygame.Rect(box_x, cb_y, box_w, box_h), border_radius=8)
    cb_label = font.render("Captured Black", True, (255, 255, 255))
    screen.blit(cb_label, (box_x + 5, cb_y + 5))
    draw_captured_row(screen, captured_black, Color.BLACK, (box_x + 5, cb_y + 38))


def draw_captured_row(
    screen: pygame.Surface,
    captured: List[PieceType],
    color: Color,
    start_pos: Tuple[int, int],
) -> None:
    x, y = start_pos
    spacing = 32
    color_key = color.value
    for pt in captured:
        letter = PIECE_LETTERS[pt]
        sprite = COLORED_SPRITES[("classical", color_key, letter)]
        draw_piece_sprite(screen, sprite, (x + 16, y), scale=0.4)
        x += spacing
