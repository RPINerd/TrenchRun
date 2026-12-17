import pygame
import pytest

from trenchrun import config as cfg
from trenchrun import render, screens, utils
from trenchrun.screens import (
    GameplayScreen,
    MainMenuScreen,
    VictoryScreen,
)


def key_event(event_type: int, key: int) -> pygame.event.Event:
    return pygame.event.Event(event_type, key=key)


@pytest.mark.parametrize(
    ("key", "screen_type"),
    [
        (pygame.K_SPACE, GameplayScreen),
        (pygame.K_v, VictoryScreen),
    ],
)
def test_menu_keys_start_expected_screen(
    key: int,
    screen_type: type,
    game_stub: object,
    monkeypatch: pytest.MonkeyPatch,
) -> None:
    monkeypatch.setattr(screens.utils, "create_barriers", lambda: [])
    menu = MainMenuScreen(game_stub)

    menu.handle_events([key_event(pygame.KEYDOWN, key)])

    assert isinstance(game_stub.active_screen, screen_type)


def test_menu_q_toggles_violent_death(game_stub: object) -> None:
    menu = MainMenuScreen(game_stub)

    menu.handle_events([key_event(pygame.KEYDOWN, pygame.K_q)])
    assert game_stub.violent_death
    menu.handle_events([key_event(pygame.KEYDOWN, pygame.K_q)])
    assert not game_stub.violent_death


def test_menu_escape_stops_game(game_stub: object) -> None:
    MainMenuScreen(game_stub).handle_events([key_event(pygame.KEYDOWN, pygame.K_ESCAPE)])

    assert not game_stub.running


def test_gameplay_steering_responds_to_keydown_and_keyup(
    gameplay_screen: GameplayScreen,
) -> None:
    gameplay_screen.handle_events([key_event(pygame.KEYDOWN, pygame.K_RIGHT)])
    assert gameplay_screen.ship.acceleration[0] == cfg.ACCELERATION_MSS

    gameplay_screen.handle_events([key_event(pygame.KEYUP, pygame.K_RIGHT)])
    assert gameplay_screen.ship.acceleration[0] == 0


def test_gameplay_space_only_fires_after_reaching_launch_zone(
    gameplay_screen: GameplayScreen,
) -> None:
    event = key_event(pygame.KEYDOWN, pygame.K_SPACE)

    gameplay_screen.handle_events([event])
    assert not gameplay_screen.torpedos.launched

    gameplay_screen.ship.reached_launch_zone = True
    gameplay_screen.handle_events([event])

    assert gameplay_screen.torpedos.launched
    assert gameplay_screen.ship.torpedos_launched
    assert gameplay_screen.ship.movement_factor == cfg.FPS


@pytest.mark.parametrize("torpedo_state", ["launched", "impact"])
def test_gameplay_reports_out_of_ammo(
    gameplay_screen: GameplayScreen,
    torpedo_state: str,
) -> None:
    gameplay_screen.ship.reached_launch_zone = True
    setattr(gameplay_screen.torpedos, torpedo_state, True)

    gameplay_screen.handle_events([key_event(pygame.KEYDOWN, pygame.K_SPACE)])

    assert gameplay_screen.message == {"text": "Out of ammo!!", "timer": 45}


def test_gameplay_escape_returns_to_main_menu(
    gameplay_screen: GameplayScreen,
    game_stub: object,
) -> None:
    gameplay_screen.handle_events([key_event(pygame.KEYDOWN, pygame.K_ESCAPE)])

    assert isinstance(game_stub.active_screen, MainMenuScreen)


@pytest.mark.parametrize(
    ("blocks", "x", "y", "z", "expected"),
    [
        ([0, 0, 0, 0, 1, 0, 0, 0, 0], 0.0, 0.0, 105.0, True),
        ([0] * 9, 0.0, 0.0, 105.0, False),
        ([1, 0, 0, 0, 0, 0, 0, 0, 0], -3.3, -3.3, 105.0, True),
        ([0, 0, 0, 0, 1, 0, 0, 0, 0], 4.0, 4.0, 105.0, False),
        ([0, 0, 0, 0, 1, 0, 0, 0, 0], 0.0, 0.0, 99.0, False),
    ],
)
def test_collision_detection_uses_barrier_depth_and_openings(
    gameplay_screen: GameplayScreen,
    blocks: list[int],
    x: float,
    y: float,
    z: float,
    expected: bool,
) -> None:
    gameplay_screen.barriers = [(100.0, 10, blocks)]
    gameplay_screen.ship.position[:] = [x, y, z]

    assert gameplay_screen.check_for_collisions() is expected


def test_collision_detection_handles_exhausted_barrier_list(
    gameplay_screen: GameplayScreen,
) -> None:
    gameplay_screen.barriers = []
    gameplay_screen.current_barrier_index = 0

    assert not gameplay_screen.check_for_collisions()


def test_gameplay_collision_sets_game_over_message(
    gameplay_screen: GameplayScreen,
) -> None:
    gameplay_screen.barriers = [(100.0, 10, [0, 0, 0, 0, 1, 0, 0, 0, 0])]
    gameplay_screen.ship.position[2] = 100.0
    gameplay_screen.message["timer"] = 0

    gameplay_screen.update()

    assert gameplay_screen.dead
    assert gameplay_screen.message["text"] == "Game over!"


def test_dead_gameplay_returns_to_menu_after_message(
    gameplay_screen: GameplayScreen,
    game_stub: object,
) -> None:
    gameplay_screen.dead = True
    gameplay_screen.message["timer"] = 0

    gameplay_screen.update()

    assert isinstance(game_stub.active_screen, MainMenuScreen)


def test_gameplay_message_timer_decrements(
    gameplay_screen: GameplayScreen,
    monkeypatch: pytest.MonkeyPatch,
) -> None:
    messages: list[str] = []
    monkeypatch.setattr(render, "message", lambda _surface, text: messages.append(text))
    gameplay_screen.message = {"text": "Keep going", "timer": 2}

    gameplay_screen.update()

    assert messages == ["Keep going"]
    assert gameplay_screen.message["timer"] == 1


def test_main_menu_render_delegates_to_menu_renderers(
    game_stub: object,
    monkeypatch: pytest.MonkeyPatch,
) -> None:
    calls: list[str] = []
    monkeypatch.setattr(render, "stars", lambda *_args: calls.append("stars"))
    monkeypatch.setattr(render, "deathstar", lambda *_args: calls.append("deathstar"))
    monkeypatch.setattr(render, "intro_text", lambda *_args: calls.append("intro"))

    MainMenuScreen(game_stub).render(game_stub.screen)

    assert calls == ["stars", "deathstar", "intro"]


def test_gameplay_render_delegates_to_scene_renderers(
    gameplay_screen: GameplayScreen,
    game_stub: object,
    monkeypatch: pytest.MonkeyPatch,
) -> None:
    calls: list[str] = []
    for name in (
        "death",
        "trench",
        "barriers",
        "exhaust_port",
        "torpedoes",
        "distance",
        "debug",
    ):
        monkeypatch.setattr(render, name, lambda *_args, name=name: calls.append(name))
    gameplay_screen.dead = True
    gameplay_screen.torpedos.launched = True

    gameplay_screen.render(game_stub.screen)

    assert calls == [
        "death",
        "trench",
        "barriers",
        "exhaust_port",
        "torpedoes",
        "distance",
        "debug",
    ]


def test_dead_gameplay_waits_for_message_before_returning_to_menu(
    gameplay_screen: GameplayScreen,
    game_stub: object,
    monkeypatch: pytest.MonkeyPatch,
) -> None:
    monkeypatch.setattr(render, "message", lambda *_args: None)
    gameplay_screen.dead = True
    gameplay_screen.message["timer"] = 2
    position = gameplay_screen.ship.get_position()

    gameplay_screen.update()

    assert gameplay_screen.message["timer"] == 1
    assert gameplay_screen.ship.get_position() == position
    assert game_stub.active_screen is None


def test_gameplay_advances_to_the_next_barrier(gameplay_screen: GameplayScreen) -> None:
    gameplay_screen.barriers = [
        (100.0, 5, [0] * 9),
        (200.0, 5, [0] * 9),
    ]
    gameplay_screen.ship.position[2] = 101.0
    gameplay_screen.message["timer"] = 0

    gameplay_screen.update()

    assert gameplay_screen.current_barrier_index == 1


def test_gameplay_displays_torpedo_impact_message(
    gameplay_screen: GameplayScreen,
    monkeypatch: pytest.MonkeyPatch,
) -> None:
    gameplay_screen.message["timer"] = 0
    gameplay_screen.torpedos.launched = True
    monkeypatch.setattr(gameplay_screen.torpedos, "travel", lambda: None)
    monkeypatch.setattr(gameplay_screen.torpedos, "check_impact", lambda: None)
    monkeypatch.setattr(
        gameplay_screen.torpedos,
        "bullseye_check",
        lambda: "Great shot!",
    )

    gameplay_screen.update()

    assert gameplay_screen.message["text"] == "Great shot!"


def test_bullseye_transitions_gameplay_to_victory(
    gameplay_screen: GameplayScreen,
    game_stub: object,
) -> None:
    gameplay_screen.message["timer"] = 0
    gameplay_screen.ship.position[2] = cfg.TRENCH_LENGTH + 61
    gameplay_screen.torpedos.launched = True
    gameplay_screen.torpedos.impact = True
    gameplay_screen.torpedos.bullseye = True

    gameplay_screen.update()

    assert isinstance(game_stub.active_screen, VictoryScreen)


def test_victory_screen_escape_returns_to_menu(
    game_stub: object,
) -> None:
    VictoryScreen(game_stub).handle_events([key_event(pygame.KEYDOWN, pygame.K_ESCAPE)])

    assert isinstance(game_stub.active_screen, MainMenuScreen)


def test_victory_countdown_and_animation_branches(
    game_stub: object,
    monkeypatch: pytest.MonkeyPatch,
) -> None:
    victory = VictoryScreen(game_stub)
    victory.explosion_countdown = 1
    victory.update()
    assert victory.explosion_countdown == 0

    deathstar_calls: list[tuple[object, ...]] = []
    particles_calls: list[object] = []
    monkeypatch.setattr(render, "stars", lambda *_args: None)
    monkeypatch.setattr(render, "deathstar", lambda *args: deathstar_calls.append(args))
    monkeypatch.setattr(render, "particles", lambda *_args: particles_calls.append("draw"))
    monkeypatch.setattr(utils, "create_particles", lambda: ["fresh"])
    monkeypatch.setattr(utils, "move_particles", lambda particles: particles + ["moved"])
    surface = game_stub.screen

    victory.explosion_countdown = 180
    victory.render(surface)
    assert len(deathstar_calls) == 1

    victory.explosion_countdown = 0
    victory.render(surface)
    assert len(deathstar_calls) == 2
    assert len(deathstar_calls[-1]) == 2

    victory.explosion_countdown = -160
    victory.render(surface)
    assert victory.particles == ["fresh"]

    victory.explosion_countdown = -161
    victory.render(surface)
    assert particles_calls == ["draw"]
    assert victory.particles == ["fresh", "moved"]

    victory.explosion_countdown = -400
    victory.render(surface)
    assert isinstance(game_stub.active_screen, MainMenuScreen)
