import pytest

from server import analyze_args, valid_players


def player(**kw):
    p = {"nombre": "Ana", "estatura_m": 1.74, "alcance_parado_m": 2.25, "color": "#5b9bff", "firma": {"torso": [0] * 7, "shorts": [0] * 7}}
    p.update(kw)
    return p


def test_a_complete_player_is_valid():
    valid_players({"ana": player()})


@pytest.mark.parametrize("players", [[], {"x": 1}, {"Ana López": player()}, {"ana": player(nombre=" ")}, {"ana": player(estatura_m=17.4)}, {"ana": player(firma={"torso": [0] * 7})}])
def test_bad_players_are_rejected(players):
    with pytest.raises(ValueError):
        valid_players(players)


def test_analyze_needs_every_input_and_uses_the_ball_pass_if_present(tmp_path):
    for n in ("points.json", "scan.jsonl", "regs.jsonl", "cam_ref1318.json", "players.json"):
        (tmp_path / n).write_text("{}")
    args, missing = analyze_args(tmp_path)
    assert missing == ["meta.json"]
    (tmp_path / "meta.json").write_text("{}")
    (tmp_path / "balls.jsonl").write_text("")
    args, missing = analyze_args(tmp_path)
    assert not missing
    assert args[3] == "cam_ref1318.json" and args[-1] == "balls.jsonl"
