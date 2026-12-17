import pygame
import pytest

from trenchrun import trench


@pytest.mark.parametrize(
    ("display_ready", "font_ready", "missing"),
    [(False, True, "display"), (True, False, "font")],
)
def test_game_initialization_reports_missing_subsystem_and_quits(
    monkeypatch: pytest.MonkeyPatch,
    display_ready: bool,
    font_ready: bool,
    missing: str,
) -> None:
    quit_calls: list[bool] = []
    monkeypatch.setattr(trench.pygame, "init", lambda: None)
    monkeypatch.setattr(trench.pygame.display, "get_init", lambda: display_ready)
    monkeypatch.setattr(trench.pygame.font, "get_init", lambda: font_ready)
    monkeypatch.setattr(trench.pygame, "quit", lambda: quit_calls.append(True))

    with pytest.raises(RuntimeError, match=missing):
        trench.Game()

    assert quit_calls == [True]


def test_game_constructor_initializes_required_state(monkeypatch: pytest.MonkeyPatch) -> None:
    monkeypatch.setattr(trench.pygame, "init", lambda: None)
    monkeypatch.setattr(trench.pygame.display, "get_init", lambda: True)
    monkeypatch.setattr(trench.pygame.font, "get_init", lambda: True)
    monkeypatch.setattr(trench.pygame.display, "set_caption", lambda _caption: None)
    monkeypatch.setattr(trench.pygame.display, "set_mode", lambda _size: "surface")
    monkeypatch.setattr(trench.pygame.time, "Clock", lambda: "clock")
    monkeypatch.setattr(trench, "MainMenuScreen", lambda _game: "menu")
    monkeypatch.setattr(trench, "create_stars", lambda: [(1, 2)])

    game = trench.Game()

    assert game.screen == "surface"
    assert game.clock == "clock"
    assert game.active_screen == "menu"
    assert game.stars == [(1, 2)]
    assert game.running
    assert not game.violent_death


def test_game_constructor_quits_if_display_creation_fails(
    monkeypatch: pytest.MonkeyPatch,
) -> None:
    quit_calls: list[bool] = []

    def fail_set_mode(_size: tuple[int, int]) -> None:
        raise pygame.error("no display")

    monkeypatch.setattr(trench.pygame, "init", lambda: None)
    monkeypatch.setattr(trench.pygame.display, "get_init", lambda: True)
    monkeypatch.setattr(trench.pygame.font, "get_init", lambda: True)
    monkeypatch.setattr(trench.pygame.display, "set_caption", lambda _caption: None)
    monkeypatch.setattr(trench.pygame.display, "set_mode", fail_set_mode)
    monkeypatch.setattr(trench.pygame, "quit", lambda: quit_calls.append(True))

    with pytest.raises(pygame.error, match="no display"):
        trench.Game()

    assert quit_calls == [True]


def test_game_run_handles_quit_and_releases_pygame(monkeypatch: pytest.MonkeyPatch) -> None:
    calls: list[str] = []

    class SurfaceStub:
        def fill(self, colour: tuple[int, int, int]) -> None:
            calls.append(f"fill:{colour}")

    class ClockStub:
        def tick(self, fps: int) -> None:
            calls.append(f"tick:{fps}")

    class ScreenStub:
        def handle_events(self, events: list[pygame.event.Event]) -> None:
            calls.append(f"events:{len(events)}")

        def update(self) -> None:
            calls.append("update")

        def render(self, surface: object) -> None:
            calls.append("render")

    game = object.__new__(trench.Game)
    game.screen = SurfaceStub()
    game.clock = ClockStub()
    game.running = True
    game.active_screen = ScreenStub()
    monkeypatch.setattr(
        trench.pygame.event,
        "get",
        lambda: [pygame.event.Event(pygame.QUIT)],
    )
    monkeypatch.setattr(trench.pygame.display, "flip", lambda: calls.append("flip"))
    monkeypatch.setattr(trench.pygame, "quit", lambda: calls.append("quit"))

    game.run()

    assert not game.running
    assert calls == [
        "fill:(0, 0, 0)",
        f"tick:{trench.cfg.FPS}",
        "events:1",
        "update",
        "render",
        "flip",
        "quit",
    ]


def test_game_run_releases_pygame_and_propagates_loop_errors(
    monkeypatch: pytest.MonkeyPatch,
) -> None:
    calls: list[str] = []

    class ScreenStub:
        def handle_events(self, _events: list[pygame.event.Event]) -> None:
            pass

        def update(self) -> None:
            raise RuntimeError("update failed")

        def render(self, _surface: object) -> None:
            pass

    game = object.__new__(trench.Game)
    game.screen = type("SurfaceStub", (), {"fill": lambda *_args: None})()
    game.clock = type("ClockStub", (), {"tick": lambda *_args: None})()
    game.running = True
    game.active_screen = ScreenStub()
    monkeypatch.setattr(trench.pygame.event, "get", lambda: [])
    monkeypatch.setattr(trench.pygame, "quit", lambda: calls.append("quit"))

    with pytest.raises(RuntimeError, match="update failed"):
        game.run()

    assert calls == ["quit"]
