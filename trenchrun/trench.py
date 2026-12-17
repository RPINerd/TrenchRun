"""
"""

from . import config as cfg
import pygame
from .screens import MainMenuScreen, Screen
from .utils import create_stars


class Game:

    """The primary class containing all game logic and state"""

    def __init__(self) -> None:
        """
        Initialize the game

        Initialize pygame module, game window, set up the starting screen, and call a few
        helper initialization methods
        """
        setup_complete = False
        try:
            pygame.init()
            missing_subsystems = [
                name
                for name, initialized in (
                    ("display", pygame.display.get_init()),
                    ("font", pygame.font.get_init()),
                )
                if not initialized
            ]
            if missing_subsystems:
                raise RuntimeError(
                    "Failed to initialize required Pygame subsystem(s): "
                    + ", ".join(missing_subsystems)
                )

            pygame.display.set_caption("Star Wars")
            self.screen = pygame.display.set_mode((cfg.CANVAS_WIDTH, cfg.CANVAS_HEIGHT))
            self.clock = pygame.time.Clock()
            self.running: bool = True
            self.active_screen: Screen = MainMenuScreen(self)

            self.stars: list = create_stars()
            self.violent_death: bool = False
            setup_complete = True
        finally:
            if not setup_complete:
                pygame.quit()

    def run(self) -> None:
        """Main game loop"""
        try:
            while self.running:
                self.screen.fill((0, 0, 0))
                self.clock.tick(60)

                events = pygame.event.get()
                for event in events:
                    if event.type == pygame.QUIT:
                        self.running = False
                self.active_screen.handle_events(events)
                self.active_screen.update()
                self.active_screen.render(self.screen)

                pygame.display.flip()
        finally:
            pygame.quit()

    def set_screen(self, screen: Screen) -> None:
        """Set a new active screen to be rendering"""
        self.active_screen = screen


if __name__ == "__main__":
    game = Game()
    game.run()
