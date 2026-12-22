import numpy as np

from eyes_perception.yolo_backend import parse_results, run, to_bgr


class Box:
    def __init__(self, cls, conf, xywh):
        self.cls, self.conf, self.xywh = np.array([cls]), np.array([conf]), np.array([xywh])


class Res:
    names = {0: 'person', 32: 'sports ball', 41: 'cup', 56: 'chair'}

    def __init__(self, boxes):
        self.boxes = boxes


R = Res([Box(0, 0.9, [100, 50, 40, 80]), Box(41, 0.5, [10, 20, 6, 8]), Box(56, 0.7, [1, 2, 3, 4])])


def test_parse_filters_classes():
    out = parse_results(R, ['person', 'cup', 'sports ball'])
    assert [d[0] for d in out] == ['person', 'cup']
    name, score, cx, cy, w, h = out[1]
    assert abs(score - 0.5) < 1e-6 and (cx, cy, w, h) == (10.0, 20.0, 6.0, 8.0)
    assert all(isinstance(v, float) for v in out[0][1:])


def test_parse_empty_keep_is_all():
    assert len(parse_results(R, [])) == 3
    assert parse_results(Res([]), ['cup']) == []


def test_to_bgr():
    g = np.arange(12, dtype=np.uint8).reshape(3, 4)
    b = to_bgr(g)
    assert b.shape == (3, 4, 3) and (b[..., 0] == g).all() and (b[..., 2] == g).all()
    assert to_bgr(g[..., None]).shape == (3, 4, 3)
    c = np.zeros((3, 4, 3), np.uint8)
    assert to_bgr(c) is c


def test_run_passes_bgr_and_conf():
    seen = {}

    def model(img, conf, verbose):
        seen['shape'], seen['conf'] = img.shape, conf
        return [R]

    out = run(model, np.zeros((5, 6), np.uint8), 0.25, ['person'])
    assert seen == {'shape': (5, 6, 3), 'conf': 0.25}
    assert [d[0] for d in out] == ['person']
