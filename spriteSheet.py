# sprite_sheet.py
import pygame

# Columns: King, Queen, Bishop, Knight, Rook, Pawn (left → right)
PIECE_ORDER = ["K", "Q", "B", "N", "R", "P"]


def _remove_checker_background(surf: pygame.Surface) -> pygame.Surface:
    """
    Your sprite sheet has a light grey checkerboard baked into it.
    This function makes all very-light pixels transparent, keeping the
    black outlines of the pieces.
    """
    surf = surf.convert_alpha()
    w, h = surf.get_size()
    px_array = pygame.PixelArray(surf)

    # Brutal but effective: treat all near-white pixels as transparent
    for y in range(h):
        for x in range(w):
            r, g, b, a = surf.unmap_rgb(px_array[x, y])
            # Tweak threshold if needed; 230 is a good starting point
            if r > 230 and g > 230 and b > 230:
                px_array[x, y] = (255, 255, 255, 0)

    del px_array
    return surf


def load_sprite_sheet(path: str):
    """
    Load a 2x6 chess sprite sheet and slice it into individual sprites.

    Layout assumed:
      Row 0 (top):    white  K Q B N R P
      Row 1 (bottom): black  K Q B N R P

    Returns:
      dict[(color, letter)] -> pygame.Surface
        color  = "white" or "black"
        letter = "K","Q","B","N","R","P"
    """
    sheet = pygame.image.load(path).convert_alpha()
    sheet_w, sheet_h = sheet.get_size()

    rows = 2
    cols = 6
    cell_w = sheet_w // cols
    cell_h = sheet_h // rows

    sprites = {}

    for row in range(rows):
        color = "white" if row == 0 else "black"
        for col, letter in enumerate(PIECE_ORDER):
            rect = pygame.Rect(col * cell_w, row * cell_h, cell_w, cell_h)
            sprite = sheet.subsurface(rect).copy()
            sprite = _remove_checker_background(sprite)
            sprites[(color, letter)] = sprite

    return sprites
