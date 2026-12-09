from identity import tracks


def person(x):
    return {"b": [x, 100, x + 40, 220], "kp": [[0, 0, 0]] * 17, "torso": [0] * 7, "shorts": [0] * 7}


def test_a_person_moving_slowly_is_one_track_and_two_people_are_two():
    frames = [{"t": i / 15, "people": [person(100 + 3 * i), person(600 - 2 * i)]} for i in range(12)]
    trs = sorted(tracks(frames), key=len)
    assert len(trs) == 2
    assert all(len(tr) == 12 for tr in trs)
