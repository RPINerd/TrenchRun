from collections.abc import Iterator
from types import SimpleNamespace
from collections.abc import Iterator

import pygame
import pytest

from trenchrun import config as cfg
from trenchrun import render
from trenchrun.torpedos import Torpedos


@pytest.fixture
def surface() -> Iterator[pygame.Surface]:
    pygame.font.init()
    yield pygame.Surface((cfg.CANVAS_WIDTH, cfg.CANVAS_HEIGHT))
    pygame.font.quit()


def test_render_helpers_draw_without_errors(surface: pygame.Surface) -> None:
    menu = SimpleNamespace(game=SimpleNamespace(violent_death=True))
    torpedos = Torpedos()
    torpedos.fire((0.0, 0.0, 10.0))

    render.message(surface, "first line\nsecond line")
    render.stars([(1, 1)], surface)
    render.deathstar(surface)
    render.deathstar(surface, (20, 20, 20))
    render.intro_text(menu, surface)
    render.text_centre(surface, "center", 100, 18, "White")
    render.text_right(surface, "right", (100, 100), 18, "White")
    render.death(surface, True, True)
    render.trench(surface, (0.0, 0.0, 10.0))
    render.render_barrier(surface, (0.0, 0.0, 10.0), (50.0, 5, [1] * 9))
    render.barriers(surface, [(50.0, 5, [1] * 9)], 0, (0.0, 0.0, 10.0))
    render.exhaust_port(surface, (0.0, 0.0, 10.0))
    render.torpedoes(surface, torpedos, (0.0, 0.0, 0.0))
    render.distance(surface, 100)
    render.distance(surface, 0)
    render.particles(surface, [[0.0, 0.0]])
    render.debug(surface, (0.0, 0.0, 0.0))

    assert surface.get_bounding_rect().width > 0


def test_barrier_rendering_skips_old_barriers_and_draws_back_to_front(
    monkeypatch: pytest.MonkeyPatch,
) -> None:
    rendered: list[tuple[float, int, list[int]]] = []
    barriers = [
        (50.0, 5, [1] * 9),
        (100.0, 5, [1] * 9),
        (200.0, 5, [1] * 9),
    ]
    monkeypatch.setattr(render, "render_barrier", lambda _surface, _pos, barrier: rendered.append(barrier))

    render.barriers(pygame.Surface((10, 10)), barriers, 0, (0.0, 0.0, 60.0))

    assert [barrier[0] for barrier in rendered] == [200.0, 100.0]


def test_torpedo_rendering_skips_impacted_torpedoes(monkeypatch: pytest.MonkeyPatch) -> None:
    torpedos = Torpedos()
    torpedos.fire((0.0, 0.0, 10.0))
    draws: list[object] = []
    monkeypatch.setattr(render.pygame.draw, "circle", lambda *args: draws.append(args))
    surface = pygame.Surface((10, 10))

    render.torpedoes(surface, torpedos, (0.0, 0.0, 0.0))
    torpedos.impact = True
    render.torpedoes(surface, torpedos, (0.0, 0.0, 0.0))

    assert len(draws) == 2


@pytest.mark.parametrize(
    ("dead", "violent", "tick", "expected_draws"),
    [(False, True, 0, 0), (True, False, 0, 0), (True, True, 0, 1), (True, True, 1, 0)],
)
def test_death_flash_respects_game_state_and_even_tick(
    monkeypatch: pytest.MonkeyPatch,
    dead: bool,
    violent: bool,
    tick: int,
    expected_draws: int,
) -> None:
    draws: list[object] = []
    monkeypatch.setattr(render.pygame.time, "get_ticks", lambda: tick)
    monkeypatch.setattr(render.pygame.draw, "polygon", lambda *args: draws.append(args))

    render.death(pygame.Surface((10, 10)), dead, violent)

    assert len(draws) == expected_draws
