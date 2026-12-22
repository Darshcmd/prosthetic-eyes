"""re-ID embedder tests. Pure numpy/opencv; torch/onnx tests run only when the package
and a weights file are available (REID_PTH / REID_ONNX env vars)."""
import os

import numpy as np
import pytest

from eyes_ego import reid
from eyes_ego.person_follow import (PersonFollower, bhattacharyya, color_histogram,
                                    crossing_scenario, run_scenario)


def crops(rng, n=3, mono=False):
    shape = (rng.integers(40, 120), rng.integers(20, 60)) + (() if mono else (3,))
    return [rng.integers(0, 256, shape, dtype=np.uint8) for _ in range(n)]


def test_cosine_distance():
    a = np.array([1.0, 0, 0])
    assert reid.cosine_distance(a, a) == pytest.approx(0)
    assert reid.cosine_distance(a, [0, 1.0, 0]) == pytest.approx(1)
    assert reid.cosine_distance(a, -a) == pytest.approx(2)
    assert reid.cosine_distance(3 * a, 0.5 * a) == pytest.approx(0)  # scale-free (EMA template)
    assert reid.cosine_distance(a, np.zeros(3)) == 1.0


def test_l2_normalize():
    x = reid.l2_normalize(np.random.default_rng(0).normal(size=(5, 16)))
    assert np.allclose(np.linalg.norm(x, axis=1), 1)
    assert np.all(np.isfinite(reid.l2_normalize(np.zeros((2, 4)))))


def test_mono_replicated_to_3ch():
    g = np.arange(12, dtype=np.uint8).reshape(3, 4)
    for m in (g, g[:, :, None]):
        c = reid.to_bgr3(m)
        assert c.shape == (3, 4, 3) and all(np.array_equal(c[:, :, k], g) for k in range(3))
    bgr = np.zeros((3, 4, 3), np.uint8)
    assert reid.to_bgr3(bgr) is not None and reid.to_bgr3(bgr).shape == (3, 4, 3)


def test_preprocess_shape_and_normalisation():
    pytest.importorskip('cv2')
    x = reid.preprocess([np.full((50, 20), 255, np.uint8), np.zeros((90, 40, 3), np.uint8)])
    assert x.shape == (2, 3, 256, 128) and x.dtype == np.float32
    assert np.allclose(x[0, :, 0, 0], (1 - reid.MEAN) / reid.STD, atol=1e-5)
    assert np.allclose(x[1, :, 0, 0], -reid.MEAN / reid.STD, atol=1e-5)
    # grey crop == same crop replicated to BGR
    g = np.random.default_rng(1).integers(0, 256, (60, 30), dtype=np.uint8)
    assert np.allclose(reid.preprocess([g]), reid.preprocess([np.repeat(g[:, :, None], 3, 2)]))
    # BGR -> RGB: a pure-blue BGR pixel lands in the last (B) channel
    blue = np.zeros((8, 8, 3), np.uint8)
    blue[..., 0] = 255
    assert np.allclose(reid.preprocess([blue])[0, 2, 0, 0], (1 - reid.MEAN[2]) / reid.STD[2])


def test_color_hist_backend_unchanged():
    embed, dist, thr, kind = reid.make_embedder('color_hist')
    assert (kind, dist, thr) == ('color_hist', bhattacharyya, 0.25)
    cs = crops(np.random.default_rng(0))
    assert np.allclose(embed(cs), [color_histogram(c) for c in cs])
    assert embed(crops(np.random.default_rng(1), mono=True)).shape == (3, 512)
    assert PersonFollower().app_dist_max == thr and PersonFollower().dist_fn is dist


@pytest.mark.parametrize('kind', ['osnet', 'onnx', 'nonsense'])
def test_fallback_to_color_hist_with_warning(kind, tmp_path):
    warnings = []
    missing = str(tmp_path / 'nope.pth')
    _, dist, _, used = reid.make_embedder(kind, missing, warn=warnings.append)
    assert used == 'color_hist' and dist is bhattacharyya
    assert len(warnings) == 1 and 'color_hist' in warnings[0]


def test_fallback_on_corrupt_weights(tmp_path):
    bad = tmp_path / 'bad.onnx'
    bad.write_bytes(b'not a model')
    warnings = []
    assert reid.make_embedder('onnx', str(bad), warn=warnings.append)[3] == 'color_hist'
    assert warnings


def projection_embedder(dims_in=64, dims_out=128, seed=0):
    """Deterministic stand-in for a re-ID net: random projection + L2 norm."""
    W = np.random.default_rng(seed).normal(size=(dims_in, dims_out))
    return lambda feats: reid.l2_normalize((np.asarray(feats) - 1.0 / dims_in) @ W)


class Embedded(PersonFollower):
    """Follower that embeds the scenario's raw features first (as the node does)."""

    def __init__(self, embed, **kw):
        super().__init__(dist_fn=reid.cosine_distance, app_dist_max=reid.COSINE_DIST_MAX, **kw)
        self.embed = embed

    def select(self, center, feature):
        super().select(center, self.embed([feature])[0])

    def update(self, detections, dt=1.0):
        f = self.embed([f for _, f in detections]) if detections else []
        return super().update([(c, e) for (c, _), e in zip(detections, f)], dt)


@pytest.mark.parametrize('seed', range(5))
def test_follower_with_cosine_embedder_through_occlusion(seed):
    frames = crossing_scenario(np.random.default_rng(seed))
    correct, wrong, visible = run_scenario(Embedded(projection_embedder(seed=seed)), frames)
    assert wrong == 0
    assert correct >= 0.95 * visible


def test_cosine_embedder_alone_confused_by_lookalike():
    frames = crossing_scenario(np.random.default_rng(0))
    _, wrong, _ = run_scenario(Embedded(projection_embedder(), motion_weight=0), frames)
    assert wrong > 0


# --- real weights (optional) --------------------------------------------------------
PTH, ONNX = os.environ.get('REID_PTH', ''), os.environ.get('REID_ONNX', '')


def person_like_crops():
    """Two synthetic 'people': different torso/leg grey levels and texture."""
    rng = np.random.default_rng(0)

    def person(top, legs, stripe):
        c = np.full((256, 128), 30, np.uint8)
        c[30:150, 25:103] = top
        c[30:150:stripe, 25:103] = 255 - top
        c[150:250, 35:93] = legs
        return c
    a, b = person(200, 40, 8), person(60, 180, 3)
    jit = lambda c: np.clip(c.astype(int) + rng.integers(-15, 16, c.shape), 0, 255).astype(np.uint8)  # noqa
    return [a, jit(a), b]


@pytest.mark.skipif(not os.path.isfile(PTH), reason='set REID_PTH to an OSNet .pth')
def test_osnet_torch_real_weights():
    pytest.importorskip('torchreid')
    embed, dist, thr, kind = reid.make_embedder('osnet', PTH)
    assert kind == 'osnet' and dist is reid.cosine_distance and thr == reid.COSINE_DIST_MAX
    f = embed(person_like_crops())
    assert f.shape == (3, 512) and np.allclose(np.linalg.norm(f, axis=1), 1, atol=1e-5)
    assert dist(f[0], f[1]) < dist(f[0], f[2])


@pytest.mark.skipif(not (os.path.isfile(PTH) and os.path.isfile(ONNX)),
                    reason='set REID_PTH and REID_ONNX')
def test_onnx_matches_torch():
    pytest.importorskip('torchreid')
    pytest.importorskip('onnxruntime')
    cs = person_like_crops()
    ft = reid.make_embedder('osnet', PTH)[0](cs)
    fo, _, _, kind = reid.make_embedder('onnx', ONNX)
    assert kind == 'onnx'
    assert np.abs(ft - fo(cs)).max() < 1e-4


@pytest.mark.skipif(not os.path.isfile(PTH), reason='set REID_PTH')
def test_export_onnx_roundtrip(tmp_path):
    pytest.importorskip('torchreid')
    pytest.importorskip('onnxruntime')
    out = reid.export_onnx(PTH, str(tmp_path / 'm.onnx'))
    cs = person_like_crops()
    assert np.abs(reid.onnx_embedder(out)(cs) - reid.osnet_embedder(PTH)(cs)).max() < 1e-4
