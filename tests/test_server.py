import pytest

from server import valid_players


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
