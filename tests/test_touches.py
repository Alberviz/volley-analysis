from touches import contact_kind, leaves, reversals


def test_contact_is_where_the_ball_stops_falling_and_rises_again():
    falling_then_rising = {0: (500, 100, 12), 1: (505, 140, 12), 2: (510, 170, 12), 3: (515, 150, 12), 4: (520, 120, 12)}
    assert reversals(falling_then_rising) == [2]


def test_no_contact_across_a_long_gap():
    pts = {0: (500, 100, 12), 1: (505, 140, 12), 9: (510, 120, 12)}
    assert reversals(pts) == []


def test_a_ball_still_rising_is_not_a_contact():
    pts = {0: (0, 200, 12), 1: (0, 160, 12), 2: (0, 130, 12), 3: (0, 110, 12)}
    assert reversals(pts) == []


def test_a_dig_sends_the_ball_away_and_a_catch_keeps_it():
    dig = {0: (500, 400, 12), 1: (500, 430, 12), 2: (500, 440, 12), 3: (500, 380, 12), 4: (500, 300, 12)}
    catch = {0: (500, 400, 12), 1: (500, 430, 12), 2: (500, 440, 12), 3: (500, 430, 12), 4: (500, 420, 12)}
    assert leaves(dig, 2, 60)
    assert not leaves(catch, 2, 60)


def person(lw, rw):
    kp = [[500, 100, 0.9]] * 5 + [[480, 200, 0.9], [520, 200, 0.9], [470, 260, 0.9], [530, 260, 0.9], lw + [0.9], rw + [0.9], [485, 320, 0.9], [515, 320, 0.9], [485, 400, 0.9], [515, 400, 0.9], [485, 480, 0.9], [515, 480, 0.9]]
    return {"kp": kp}


def test_hands_together_low_is_a_dig_and_high_is_a_set():
    assert contact_kind(person([495, 300], [505, 300]), (500, 310), 0.3) == "dig"
    assert contact_kind(person([495, 120], [505, 120]), (500, 100), 0.3) == "set"
    assert contact_kind(person([440, 120], [560, 120]), (500, 100), 0.3) is None
