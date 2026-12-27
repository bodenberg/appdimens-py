"""pygame / pygame-ce: HUD that keeps its proportion from 720p to 4K and ultrawide."""
import pygame

import appdimens as ad
from appdimens.integrations import bind_pygame


def draw_hud(surface, hud):
    """Draws the health box and returns its rectangle."""
    surface.fill((14, 26, 43))
    pad = int(hud.ftsdp(16))                               # fit: never crops on ultrawide
    box = pygame.Rect(pad, pad, int(hud.ftsdp(120)), int(hud.ftsdp(36)))
    pygame.draw.rect(surface, (255, 197, 61), box, border_radius=int(hud.ftsdp(8)))
    font = pygame.font.Font(None, int(hud.ftsdp(24)))
    label = font.render("HP 100", True, (14, 26, 43))
    surface.blit(label, label.get_rect(center=box.center))
    return box


def main():
    pygame.init()
    screen = pygame.display.set_mode((1280, 720), pygame.RESIZABLE)
    hud = ad.Dimens()
    follow_window = bind_pygame(hud)
    clock = pygame.time.Clock()
    while not any(event.type == pygame.QUIT for event in pygame.event.get()):
        follow_window()                                    # nothing happens when the size is the same
        draw_hud(screen, hud)
        pygame.display.flip()
        clock.tick(60)
    pygame.quit()


if __name__ == "__main__":
    main()
