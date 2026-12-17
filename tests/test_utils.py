import logging
import math

import pytest

from trenchrun import config as cfg
from trenchrun import utils


@pytest.mark.parametrize(
    ("value", "expected"),
    [(0, "00"), (10, "0a"), (255, "ff"), (256, "ff"), (42.9, "2a")],
)
def test_hex_converts_and_caps_color_components(value: int | float, expected: str) -> None:
    assert utils.hex(value) == expected


@pytest.mark.parametrize("count", [0, 1, 25])
def test_create_stars_returns_requested_number_in_canvas(count: int) -> None:
    stars = utils.create_stars(count)

    assert len(stars) == count
    assert all(0 <= x < cfg.CANVAS_WIDTH for x, _ in stars)
    assert all(0 <= y < cfg.CANVAS_HEIGHT for _, y in stars)


def test_create_barriers_are_ordered_and_have_valid_blocks() -> None:
    barriers = utils.create_barriers()

    assert barriers
    assert all(start < cfg.LAUNCH_POSITION - 150 for start, _, _ in barriers)
    assert all(5 <= length <= 9 for _, length, _ in barriers)
    assert all(len(blocks) == 9 and set(blocks) <= {0, 1} for _, _, blocks in barriers)
    assert all(left[0] < right[0] for left, right in zip(barriers, barriers[1:]))


def test_create_particles_stays_within_death_star_radius() -> None:
    particles = utils.create_particles()

    assert len(particles) == 500
    assert all(math.hypot(x, y) <= cfg.DEATH_STAR_RADIUS for x, y in particles)


def test_move_particles_expands_visible_particles_in_place() -> None:
    particles = [[2.0, -3.0], [float(cfg.CANVAS_WIDTH), 0.0]]

    result = utils.move_particles(particles)

    assert result is particles
    assert particles[0] == pytest.approx([2.2, -3.3])
    assert particles[1] == [float(cfg.CANVAS_WIDTH), 0.0]


def test_project_centers_same_depth_point_at_canvas_center() -> None:
    assert utils.project((0.0, 0.0, 10.0), (0.0, 0.0, 10.0)) == (
        cfg.CANVAS_WIDTH // 2,
        cfg.CANVAS_HEIGHT // 2,
    )


def test_project_applies_perspective_to_horizontal_and_vertical_offsets() -> None:
    x, y = utils.project((1.0, 2.0, 10.0), (0.0, 0.0, 0.0))

    assert x == pytest.approx(cfg.CANVAS_WIDTH / 2 + cfg.SCALE_WIDTH / 10.1)
    assert y == pytest.approx(cfg.CANVAS_HEIGHT / 2 + 2 * cfg.SCALE_HEIGHT / 10.1)


def test_project_clamps_points_inside_the_near_plane() -> None:
    x, y = utils.project((1.0, 1.0, 0.0), (0.0, 0.0, 0.0))

    assert x == pytest.approx(cfg.CANVAS_WIDTH / 2 + cfg.SCALE_WIDTH / 0.2)
    assert y == pytest.approx(cfg.CANVAS_HEIGHT / 2 + cfg.SCALE_HEIGHT / 0.2)


def test_timeit_preserves_result_and_logs_elapsed_time(
    monkeypatch: pytest.MonkeyPatch,
    caplog: pytest.LogCaptureFixture,
) -> None:
    times = iter((1.0, 1.125))
    monkeypatch.setattr(utils.time, "time", lambda: next(times))

    @utils.timeit
    def add(left: int, right: int) -> int:
        return left + right

    with caplog.at_level(logging.INFO, logger="trenchrun.utils"):
        result = add(2, 3)

    assert result == 5
    assert "Function add executed in 0.1250 seconds" in caplog.text
