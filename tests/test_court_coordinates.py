import numpy as np

from build_match import ground_of


class FlatCamera:
    def ground(self, u, v):
        return u / 100.0, v / 100.0


def test_ground_x_is_centred_on_the_net():
    kp = [[0, 0, 0]] * 15 + [[450, 300, 0.9], [450, 300, 0.9]]
    x, y = ground_of(FlatCamera(), np.eye(3), {"kp": kp})
    assert abs(x) < 1e-9
    assert abs(y - 3.0) < 1e-9
