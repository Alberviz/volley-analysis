from build_match import rally, serve_has_ball, serving_team, court_sides
from pose_actions import double_blocks, facing_blocks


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


def test_a_serve_needs_the_ball_above_the_server():
    frames = [{"t": i / 15} for i in range(30)]
    box = [100, 200, 200, 600]
    tossed = [[[140, 120, 160, 140]] if 10 <= i <= 13 else [] for i in range(30)]
    at_feet = [[[140, 590, 160, 610]] if 10 <= i <= 13 else [] for i in range(30)]
    assert serve_has_ball(box, 0.8, frames, tossed)
    assert not serve_has_ball(box, 0.8, frames, at_feet)


def test_a_point_never_starts_before_the_previous_one_ends():
    evs = [ev(20.5, "serve", Y=7.8), ev(23.0, "spike", "them")]
    t0, _, _ = rally(evs, 30.0, 14.0, not_before=21.0)
    assert t0 == 21.0


def test_a_net_spike_just_after_the_rival_spike_is_their_block():
    evs = [
        {"t": 10.0, "type": "spike", "team": "us", "Y": 1.3},
        {"t": 10.2, "type": "spike", "team": "them", "Y": -1.0},
        {"t": 14.0, "type": "spike", "team": "them", "Y": -2.5},
        {"t": 14.3, "type": "spike", "team": "us", "Y": 3.0},
    ]
    facing_blocks(evs)
    assert [e["type"] for e in evs] == ["spike", "block", "spike", "spike"]


def test_without_a_seen_serve_the_point_starts_before_the_players_move_again():
    evs = [{"t": 25.0, "type": "spike", "team": "us"}]
    t0, serve, kept = rally(evs, 30.0, 14.0, not_before=10.0, still=22.0)
    assert serve is None and t0 == 20.0 and len(kept) == 1
    t0, _, _ = rally(evs, 30.0, 14.0, not_before=21.0, still=22.0)
    assert t0 == 21.0


def test_the_team_that_won_the_previous_point_serves():
    prev = {"set": 1, "home": 3, "away": 2, "won": True}
    assert serving_team(prev, {"set": 1, "home": 3, "away": 3}, None) == "us"
    assert serving_team({**prev, "won": False}, {"set": 1, "home": 4, "away": 2}, None) == "them"
    assert serving_team(prev, {"set": 2, "home": 0, "away": 1}, None) is None
    assert serving_team(prev, {"set": 2, "home": 0, "away": 1}, {"team": "them"}) == "them"
    assert serving_team(prev, {"set": 1, "home": 4, "away": 3}, None) is None


def test_teams_swap_court_every_set():
    assert court_sides({1: -1}, {1, 2, 3}) == {1: -1, 2: 1, 3: -1}
    assert court_sides({2: 1, 3: 1}, {1, 2, 3}) == {1: -1, 2: 1, 3: 1}
    assert court_sides({}, {1, 2}) == {1: 1, 2: -1}


def test_an_overhead_first_touch_after_the_serve_is_a_reception():
    evs = [
        {"t": 10.0, "type": "serve", "team": "them"},
        {"t": 11.5, "type": "set", "by": "balón", "team": "us"},
        {"t": 13.0, "type": "set", "by": "balón", "team": "us"},
    ]
    _, _, kept = rally(evs, 20.0, 4.0)
    assert [e["type"] for e in kept] == ["serve", "reception", "set"]
