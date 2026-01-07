import pygame

WINDOW_WIDTH = 800
WINDOW_HEIGHT = 500


def run_start_menu() -> int:
    """
    Simple start menu where the player chooses after how many rounds
    quantum states collapse: 1, 2, or 3 rounds.

    Returns 1, 2, or 3.
    """
    pygame.init()
    screen = pygame.display.set_mode((WINDOW_WIDTH, WINDOW_HEIGHT))
    pygame.display.set_caption("Quantum Chess – Start Menu")

    title_font = pygame.font.SysFont("consolas", 40, bold=True)
    font = pygame.font.SysFont("consolas", 30, bold=True)

    options = [1, 2, 3]
    selected = 1

    button_width = 160
    button_height = 60
    spacing = 30
    start_y = 160

    running = True
    while running:
        for event in pygame.event.get():
            if event.type == pygame.QUIT:
                pygame.quit()
                return 1  # default
            elif event.type == pygame.KEYDOWN:
                if event.key == pygame.K_1:
                    selected = 1
                elif event.key == pygame.K_2:
                    selected = 2
                elif event.key == pygame.K_3:
                    selected = 3
                elif event.key in (pygame.K_RETURN, pygame.K_SPACE):
                    running = False
            elif event.type == pygame.MOUSEBUTTONDOWN and event.button == 1:
                mx, my = pygame.mouse.get_pos()
                for i, opt in enumerate(options):
                    rect = _button_rect(i, button_width, button_height, spacing, start_y)
                    if rect.collidepoint(mx, my):
                        selected = opt
                        running = False
                        break

        screen.fill((30, 30, 30))

        title_surf = title_font.render("Quantum Chess", True, (255, 255, 255))
        title_rect = title_surf.get_rect(center=(WINDOW_WIDTH // 2, 60))
        screen.blit(title_surf, title_rect)

        subtitle = "Collapse superpositions after how many rounds?"
        sub_surf = font.render(subtitle, True, (200, 200, 200))
        sub_rect = sub_surf.get_rect(center=(WINDOW_WIDTH // 2, 110))
        screen.blit(sub_surf, sub_rect)

        for i, opt in enumerate(options):
            rect = _button_rect(i, button_width, button_height, spacing, start_y)
            is_selected = (opt == selected)
            color = (0, 180, 0) if is_selected else (80, 80, 80)
            pygame.draw.rect(screen, color, rect, border_radius=8)
            text = f"{opt} round" if opt == 1 else f"{opt} rounds"
            txt_surf = font.render(text, True, (255, 255, 255))
            txt_rect = txt_surf.get_rect(center=rect.center)
            screen.blit(txt_surf, txt_rect)

        info_surf = font.render("Press 1 / 2 / 3 or click • Enter to start", True, (180, 180, 180))
        info_rect = info_surf.get_rect(center=(WINDOW_WIDTH // 2, WINDOW_HEIGHT - 40))
        screen.blit(info_surf, info_rect)

        pygame.display.flip()
        pygame.time.Clock().tick(60)

    pygame.display.quit()  # close menu window; main game will reopen its own
    return selected


def _button_rect(i: int, w: int, h: int, spacing: int, start_y: int) -> pygame.Rect:
    x = (WINDOW_WIDTH - w) // 2
    y = start_y + i * (h + spacing)
    return pygame.Rect(x, y, w, h)
