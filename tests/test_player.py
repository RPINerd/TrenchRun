import pygame
import pytest

from trenchrun import config as cfg
from trenchrun.player import PlayerShip


@pytest.mark.parametrize(
    ("z", "expected"),
    [
        (cfg.LAUNCH_POSITION - 0.1, False),
        (cfg.LAUNCH_POSITION, True),
        (cfg.EXHAUST_POSITION, True),
        (cfg.EXHAUST_POSITION + 0.1, False),
    ],
)
def test_launch_range_includes_both_boundaries(z: float, expected: bool) -> None:
    ship = PlayerShip()
    ship.position[2] = z

    assert ship._in_launch_range() is expected


@pytest.mark.parametrize(
    ("x", "y", "torpedos_launched", "expected"),
    [
        (100.0, 100.0, False, (4.2, 4.6)),
        (-100.0, -100.0, False, (-4.2, -4.6)),
        (0.0, -100.0, True, (0.0, -100.0)),
    ],
)
def test_boundary_enforcement_respects_ship_size_and_launch(
    x: float,
    y: float,
    torpedos_launched: bool,
    expected: tuple[float, float],
) -> None:
    ship = PlayerShip()
    ship.position[:2] = [x, y]
    ship.torpedos_launched = torpedos_launched

    ship._boundary_enforcement()

    assert tuple(ship.position[:2]) == pytest.approx(expected)


@pytest.mark.parametrize(
    ("key", "axis", "acceleration"),
    [
        (pygame.K_LEFT, 0, -cfg.ACCELERATION_MSS),
        (pygame.K_RIGHT, 0, cfg.ACCELERATION_MSS),
        (pygame.K_UP, 1, -cfg.ACCELERATION_MSS),
        (pygame.K_DOWN, 1, cfg.ACCELERATION_MSS),
    ],
)
def test_steer_sets_axis_acceleration(key: int, axis: int, acceleration: float) -> None:
    ship = PlayerShip()

    ship.steer(1, key)

    assert ship.acceleration[axis] == acceleration
    ship.steer(0, key)
    assert ship.acceleration[axis] == 0


def test_steer_rejects_non_movement_key() -> None:
    ship = PlayerShip()

    with pytest.raises(ValueError, match="Invalid key"):
        ship.steer(1, pygame.K_SPACE)


def test_travel_accelerates_to_cap_then_dampens() -> None:
    ship = PlayerShip()
    ship.steer(1, pygame.K_RIGHT)

    for _ in range(20):
        ship.travel()

    assert ship.velocity[0] == cfg.VELOCITY_MAX_MS

    ship.steer(0, pygame.K_RIGHT)
    ship.travel()

    assert ship.velocity[0] == pytest.approx(cfg.VELOCITY_MAX_MS * cfg.VELOCITY_DAMPEN)


def test_entering_launch_range_emits_prompt_and_slows_forward_motion() -> None:
    ship = PlayerShip()
    ship.position[2] = cfg.LAUNCH_POSITION

    message = ship.travel()

    assert ship.reached_launch_zone
    assert ship.movement_factor == cfg.FPS * 4
    assert ship.position[2] == pytest.approx(cfg.LAUNCH_POSITION + 0.25)
    assert message == "You're all clear kid, now let's\nblow this thing and go home!"


@pytest.mark.parametrize(
    ("torpedos_launched", "expected_message"),
    [
        (False, "You forgot to fire the torpedoes!\nPull up, pull up!"),
        (True, None),
    ],
)
def test_reaching_exhaust_starts_pullup(
    torpedos_launched: bool,
    expected_message: str | None,
) -> None:
    ship = PlayerShip()
    ship.position[2] = cfg.EXHAUST_POSITION + 1
    ship.torpedos_launched = torpedos_launched

    message = ship.travel()

    assert ship.acceleration[1] == -cfg.ACCELERATION_MSS
    assert message == expected_message
