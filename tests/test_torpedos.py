import pytest

from trenchrun import config as cfg
from trenchrun.torpedos import Torpedos


def test_fire_positions_both_torpedoes_and_ignores_repeat_launch() -> None:
    torpedos = Torpedos()
    torpedos.fire((2.0, 3.0, 4.0))
    first_launch = torpedos.launch_position
    left = torpedos.l_torpedo.copy()
    right = torpedos.r_torpedo.copy()

    torpedos.fire((8.0, 9.0, 10.0))

    assert first_launch == (2.0, 3.0, 4.0)
    assert left == [2.0 - cfg.TORPEDO_SPAN / 2, 3.4, 4.0]
    assert right == [2.0 + cfg.TORPEDO_SPAN / 2, 3.4, 4.0]
    assert torpedos.launch_position == first_launch
    assert torpedos.l_torpedo == left
    assert torpedos.r_torpedo == right


def test_torpedoes_begin_dropping_when_remaining_range_is_low() -> None:
    torpedos = Torpedos()
    torpedos.fire((0.0, 0.0, 0.0))

    for _ in range(52):
        torpedos.travel()

    assert torpedos.range == pytest.approx(6.4)
    assert torpedos.l_torpedo[1] == pytest.approx(0.4)

    torpedos.travel()

    assert torpedos.range == pytest.approx(4.6)
    assert torpedos.l_torpedo[1] == pytest.approx(-0.5)
    assert torpedos.r_torpedo[1] == pytest.approx(-0.5)


def test_impact_waits_for_floor_contact_then_checks_target() -> None:
    torpedos = Torpedos()
    torpedos.fire((0.0, 0.0, cfg.EXHAUST_POSITION))
    torpedos.l_torpedo[1] = -4.9

    torpedos.check_impact()

    assert not torpedos.impact
    assert not torpedos.bullseye

    torpedos.l_torpedo[1] = -5.0
    torpedos.check_impact()

    assert torpedos.impact
    assert torpedos.bullseye


def test_torpedo_fired_at_launch_zone_start_hits_exhaust_port() -> None:
    torpedos = Torpedos()
    torpedos.fire((0.0, 0.0, cfg.LAUNCH_POSITION))

    for _ in range(120):
        if torpedos.impact:
            break
        torpedos.travel()
        torpedos.check_impact()

    assert torpedos.impact
    assert torpedos.bullseye


@pytest.mark.parametrize(
    "start_z",
    [cfg.LAUNCH_POSITION - 2.0, cfg.LAUNCH_POSITION + 2.0],
)
def test_torpedo_misses_when_impact_falls_outside_port(
    start_z: float,
) -> None:
    torpedos = Torpedos()
    torpedos.fire((0.0, 0.0, start_z))

    for _ in range(120):
        if torpedos.impact:
            break
        torpedos.travel()
        torpedos.check_impact()

    assert torpedos.impact
    assert not torpedos.bullseye


def test_impact_messages_distinguish_hit_and_miss() -> None:
    torpedos = Torpedos()

    assert torpedos.bullseye_check() is None

    torpedos.impact = True
    assert torpedos.bullseye_check() == "Negative - It just impacted off the surface.."

    torpedos.bullseye = True
    assert torpedos.bullseye_check() == "Great shot kid!\nThat was one in a million!"


def test_travel_stops_after_impact() -> None:
    torpedos = Torpedos()
    torpedos.fire((0.0, 0.0, 10.0))
    torpedos.impact = True
    before = (torpedos.range, torpedos.l_torpedo.copy(), torpedos.r_torpedo.copy())

    torpedos.travel()

    assert (torpedos.range, torpedos.l_torpedo, torpedos.r_torpedo) == before
