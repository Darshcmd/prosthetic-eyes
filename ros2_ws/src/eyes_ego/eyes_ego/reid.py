"""Person re-ID appearance embedders for person-follow mode.

make_embedder(kind, weights) -> (embed, dist_fn, app_dist_max, kind_used).
embed(list of HxW or HxWx3 BGR/mono crops) -> (N, D) features.

Backends:
  'color_hist'  joint BGR histogram + Bhattacharyya (weak on mono8 OV9281 images).
  'osnet'       torchreid OSNet + .pth weights (huggingface.co/kaiyangzhou/osnet, MIT).
  'onnx'        onnxruntime on an exported OSNet .onnx (the Jetson path).
Network backends take 256x128 RGB with ImageNet normalisation (mono replicated to
3 channels) and return L2-normalised vectors; distance = cosine distance.
torch / torchreid / onnxruntime are optional: a missing package or weights file
falls back to color_hist with a warning.

Weights: only load .pth files from a trusted source (the official ones are legacy
pickles and need weights_only=False).
Export: python -m eyes_ego.reid export osnet_x0_25_msmt17.pth osnet_x0_25.onnx
"""
import os
import pickle

import numpy as np

from .person_follow import bhattacharyya, color_histogram

INPUT_HW = (256, 128)
MEAN = np.array([0.485, 0.456, 0.406], np.float32)
STD = np.array([0.229, 0.224, 0.225], np.float32)
# Cosine-distance gate for OSNet x0_25 (MSMT17) features. Measured on hand-cropped people
# (ultralytics bus.jpg / zidane.jpg, jittered + partially occluded views): same person
# full-vs-partial max 0.38 grey / 0.45 colour; different people p5 0.26 grey / 0.42 colour.
# At 0.35: grey accepts 100% same / rejects 91% different; colour 97% / 99%. The motion
# gate handles the rest (two dark suits sit at 0.24 in grey).
COSINE_DIST_MAX = 0.35
HIST_DIST_MAX = 0.25  # Bhattacharyya, PersonFollower's historical default


def l2_normalize(x, eps=1e-12):
    x = np.asarray(x, np.float32)
    return x / np.maximum(np.linalg.norm(x, axis=-1, keepdims=True), eps)


def cosine_distance(a, b):
    """1 - cos(a, b). Re-normalises: the follower's EMA template drifts off the unit sphere."""
    a, b = np.ravel(a), np.ravel(b)
    na, nb = np.linalg.norm(a), np.linalg.norm(b)
    if na == 0 or nb == 0:
        return 1.0
    return float(1.0 - np.dot(a, b) / (na * nb))


def to_bgr3(crop):
    """Mono8 (HxW or HxWx1) -> HxWx3 by replication; 3-channel passes through."""
    crop = np.asarray(crop)
    if crop.ndim == 2:
        crop = crop[:, :, None]
    if crop.shape[2] == 1:
        crop = np.repeat(crop, 3, axis=2)
    return crop


def preprocess(crops):
    """List of BGR/mono crops -> (N, 3, 256, 128) float32, RGB, ImageNet-normalised."""
    import cv2
    out = np.empty((len(crops), 3) + INPUT_HW, np.float32)
    for i, c in enumerate(crops):
        c = cv2.resize(to_bgr3(c), (INPUT_HW[1], INPUT_HW[0]), interpolation=cv2.INTER_LINEAR)
        rgb = c[:, :, ::-1].astype(np.float32) / 255.0
        out[i] = ((rgb - MEAN) / STD).transpose(2, 0, 1)
    return out


def color_hist_embed(crops):
    return np.stack([color_histogram(to_bgr3(c)) for c in crops]) if len(crops) else np.zeros(
        (0, 512))


def load_osnet(weights, arch='osnet_x0_25'):
    """torchreid OSNet in eval mode with `weights` loaded (classifier dropped)."""
    import torch
    from torchreid.models import build_model
    model = build_model(arch, num_classes=1000, pretrained=False)
    try:
        sd = torch.load(weights, map_location='cpu', weights_only=True)
    except pickle.UnpicklingError:  # official checkpoints are pre-1.6 pickles: trusted files only
        sd = torch.load(weights, map_location='cpu', weights_only=False)
    sd = sd.get('state_dict', sd)
    sd = {k[7:] if k.startswith('module.') else k: v for k, v in sd.items()}
    own = model.state_dict()
    sd = {k: v for k, v in sd.items() if k in own and own[k].shape == v.shape}
    missing = [k for k in own if k not in sd and not k.startswith('classifier')]
    if missing:
        raise ValueError(f'{weights}: {len(missing)} backbone tensors missing, e.g. {missing[0]}')
    model.load_state_dict(sd, strict=False)
    return model.eval()


def osnet_embedder(weights, arch='osnet_x0_25'):
    import torch
    model = load_osnet(weights, arch)

    def embed(crops):
        if not len(crops):
            return np.zeros((0, 512), np.float32)
        with torch.no_grad():
            f = model(torch.from_numpy(preprocess(crops))).numpy()
        return l2_normalize(f)
    return embed


def onnx_embedder(path, providers=None):
    import onnxruntime as ort
    avail = ort.get_available_providers()
    providers = providers or [p for p in ('TensorrtExecutionProvider', 'CUDAExecutionProvider',
                                          'CPUExecutionProvider') if p in avail]
    sess = ort.InferenceSession(path, providers=providers)
    name = sess.get_inputs()[0].name
    fixed_batch = isinstance(sess.get_inputs()[0].shape[0], int)

    def embed(crops):
        if not len(crops):
            return np.zeros((0, sess.get_outputs()[0].shape[-1]), np.float32)
        x = preprocess(crops)
        if fixed_batch:
            f = np.concatenate([sess.run(None, {name: x[i:i + 1]})[0] for i in range(len(x))])
        else:
            f = sess.run(None, {name: x})[0]
        return l2_normalize(f)
    return embed


def make_embedder(kind='color_hist', weights='', arch='osnet_x0_25', warn=print):
    """Returns (embed, dist_fn, app_dist_max, kind_used); falls back to color_hist on failure."""
    if kind in ('osnet', 'onnx'):
        try:
            if not weights or not os.path.isfile(weights):
                raise FileNotFoundError(f'weights file not found: {weights!r}')
            embed = osnet_embedder(weights, arch) if kind == 'osnet' else onnx_embedder(weights)
            return embed, cosine_distance, COSINE_DIST_MAX, kind
        except Exception as e:  # noqa: BLE001 (onnxruntime raises its own types)
            warn(f're-ID backend {kind!r} unavailable ({type(e).__name__}: {e}); '
                 'falling back to color_hist (weak on mono8)')
    elif kind != 'color_hist':
        warn(f'unknown embed {kind!r}; using color_hist')
    return color_hist_embed, bhattacharyya, HIST_DIST_MAX, 'color_hist'


def export_onnx(weights, out, arch='osnet_x0_25', opset=17):
    """OSNet .pth -> .onnx with dynamic batch (needs torch + torchreid)."""
    import torch
    model = load_osnet(weights, arch)
    x = torch.zeros((1, 3) + INPUT_HW)
    kw = dict(input_names=['images'], output_names=['features'], opset_version=opset,
              dynamic_axes={'images': {0: 'n'}, 'features': {0: 'n'}})
    try:
        torch.onnx.export(model, x, out, dynamo=False, **kw)
    except TypeError:  # torch < 2.5 has no `dynamo` kwarg
        torch.onnx.export(model, x, out, **kw)
    return out


def main(argv=None):
    import argparse
    ap = argparse.ArgumentParser(description='OSNet re-ID utilities')
    sub = ap.add_subparsers(dest='cmd', required=True)
    e = sub.add_parser('export', help='export OSNet .pth to .onnx')
    e.add_argument('weights')
    e.add_argument('out')
    e.add_argument('--arch', default='osnet_x0_25')
    e.add_argument('--opset', type=int, default=17)
    a = ap.parse_args(argv)
    print(export_onnx(a.weights, a.out, a.arch, a.opset))


if __name__ == '__main__':
    main()
