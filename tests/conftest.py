import pygame
import pytest

from trenchrun import config as cfg
from trenchrun.screens import GameplayScreen


class GameStub:
    def __init__(self) -> None:
        self.active_screen: object | None = None
        self.running = True
        self.violent_death = False
        self.stars: list[tuple[int, int]] = []
        self.screen = pygame.Surface((cfg.CANVAS_WIDTH, cfg.CANVAS_HEIGHT))

    def set_screen(self, screen: object) -> None:
        self.active_screen = screen


@pytest.fixture
def game_stub() -> GameStub:
    return GameStub()


@pytest.fixture
def gameplay_screen(monkeypatch: pytest.MonkeyPatch, game_stub: GameStub) -> GameplayScreen:
    monkeypatch.setattr(
        "trenchrun.screens.utils.create_barriers",
        lambda: [(cfg.TRENCH_LENGTH + 100, 5, [0] * 9)],
    )
    return GameplayScreen(game_stub)
