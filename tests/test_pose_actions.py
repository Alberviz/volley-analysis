import numpy as np

from pose_actions import body, classify, pose_of

STANDING = {
    0: (100, 50), 1: (97, 47), 2: (103, 47), 3: (94, 50), 4: (106, 50),
    5: (90, 80), 6: (110, 80), 7: (86, 105), 8: (114, 105), 9: (85, 130), 10: (115, 130),
    11: (93, 140), 12: (107, 140), 13: (93, 180), 14: (107, 180), 15: (93, 220), 16: (107, 220),
}


def kp(**moves):
    pts = dict(STANDING)
    for k, v in moves.items():
        pts[int(k[1:])] = v
    return [[*pts[i], 0.9] for i in range(17)]


def test_one_arm_up_in_the_air_near_the_net_is_a_spike():
    b = body(kp(k8=(112, 45), k10=(114, 10)))
    assert pose_of(b, lift=0.5) == "one_up_air"
    assert classify("one_up_air", 0.0, 2.0, True) == "spike"


def test_spike_pose_far_from_the_net_is_not_a_spike():
    assert classify("one_up_air", 0.0, 5.5, True) is None


def test_arm_up_at_the_back_of_the_court_is_a_serve():
    b = body(kp(k8=(112, 45), k10=(114, 10)))
    assert pose_of(b, lift=0.0) == "one_up"
    assert classify("one_up", 1.0, 7.8, False) == "serve"


def test_both_arms_up_in_the_air_at_the_net_is_a_block():
    b = body(kp(k7=(88, 45), k9=(86, 10), k8=(112, 45), k10=(114, 10)))
    assert pose_of(b, lift=0.5) == "both_up"
    assert classify("both_up", 0.0, 0.6, True) == "block"
    assert classify("both_up", 0.0, 0.6, False) is None


def test_standing_with_arms_down_is_nothing():
    assert pose_of(body(kp()), lift=0.0) is None


def test_someone_lying_on_the_floor_is_never_an_action():
    lying = [[100 + i * 6, 200 + (i % 3), 0.9] for i in range(17)]
    lying[10] = [140, 120, 0.9]
    assert pose_of(body(lying), lift=0.5) is None


def test_outside_the_court_is_never_an_action():
    assert classify("one_up_air", 7.0, 2.0, True) is None
    assert np.isfinite(2.0)
