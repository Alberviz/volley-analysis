from build_match import rally
from pose_actions import double_blocks


def ev(t, typ, team="us", Y=0.5):
    return {"t": t, "type": typ, "team": team, "Y": Y}


def test_the_rally_starts_at_the_last_serve_and_drops_what_came_before():
    evs = [ev(1.0, "serve", Y=7.8), ev(1.1, "set"), ev(9.1, "set"), ev(10.6, "serve", Y=7.8), ev(12.0, "spike", "them")]
    t0, serve, kept = rally(evs, 16.0, 0.0)
    assert serve["t"] == 10.6
    assert t0 == 9.6
    assert [e["t"] for e in kept] == [10.6, 12.0]


def test_a_serve_too_close_to_the_end_is_not_the_start():
    evs = [ev(5.0, "spike"), ev(14.0, "serve", Y=7.8)]
    t0, serve, kept = rally(evs, 16.0, 0.0)
    assert serve is None and t0 == 0.0
    assert [e["type"] for e in kept] == ["spike"]


def test_first_dig_of_the_receiving_team_is_the_reception():
    evs = [ev(2.0, "serve", "them", Y=-7.8), ev(3.0, "dig"), ev(6.0, "dig")]
    _, _, kept = rally(evs, 12.0, 0.0)
    assert [e["type"] for e in kept] == ["serve", "reception", "defense"]


def test_a_spike_next_to_a_teammate_blocking_is_a_double_block():
    evs = [ev(5.0, "block", Y=0.3), ev(5.2, "spike", Y=-0.4), ev(5.3, "spike", Y=3.4), ev(5.2, "spike", "them", Y=-0.8)]
    assert [e["type"] for e in double_blocks(evs)] == ["block", "block", "spike", "spike"]
