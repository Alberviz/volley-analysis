import pytest

from server import analyze_args, export_cmd, valid_players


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


def test_export_cuts_each_segment_exactly_and_joins_them():
    cmd = export_cmd("v.mp4", [[10, 12.5], [30, 31]], "o.mp4")
    assert cmd[cmd.index("-i") - 4:cmd.index("-i") + 2] == ["-ss", "10.000", "-to", "12.500", "-i", "v.mp4"]
    assert "[0:v][0:a][1:v][1:a]concat=n=2:v=1:a=1[v][a]" in cmd
    assert "[0:v][1:v]concat=n=2:v=1:a=0[v]" in export_cmd("v.mp4", [[1, 2], [3, 4]], "o.mp4", audio=False)


def test_export_rejects_bad_montages():
    for segs in ([], None, [[5, 3]], [[-1, 2]], [[0, 4000]], [["a", 2]]):
        with pytest.raises((ValueError, TypeError)):
            export_cmd("v.mp4", segs, "o.mp4")
