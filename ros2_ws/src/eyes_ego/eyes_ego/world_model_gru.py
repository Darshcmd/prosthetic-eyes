"""World model B: a small GRU that predicts a moving cup's destination slot
from the first part of its trajectory. PyTorch is optional.

Train:  python -m eyes_ego.world_model_gru --epochs 15
"""
import argparse

import numpy as np

from .world_model import model_a_accuracy, simulate_swap

try:
    import torch
    from torch import nn
except ImportError:  # the rest of eyes_ego must work without torch
    torch = None
    nn = None

N_SLOTS = 6
SPACING = 0.1
MAX_LEN = 12


def make_dataset(rng, count, frac=0.3, n=N_SLOTS, spacing=SPACING):
    """Inputs: first `frac` of the track, relative to the start slot, in slot
    units, zero-padded to MAX_LEN. Target: partner offset j - i shifted to 0..2n-2."""
    X = np.zeros((count, MAX_LEN, 2), np.float32)
    L = np.zeros(count, np.int64)
    Y = np.zeros(count, np.int64)
    for k in range(count):
        ti, _, i, j = simulate_swap(rng, n, spacing)
        f = min(MAX_LEN, max(2, int(frac * len(ti))))
        rel = (ti[:f] - np.array([i * spacing, 0.0])) / spacing
        X[k, :f] = rel
        L[k] = f
        Y[k] = (j - i) + (n - 1)
    return X, L, Y


if nn is not None:
    class DestinationGRU(nn.Module):
        def __init__(self, hidden=32, n=N_SLOTS):
            super().__init__()
            self.gru = nn.GRU(2, hidden, batch_first=True)
            self.head = nn.Linear(hidden, 2 * n - 1)

        def forward(self, x, lengths):
            out, _ = self.gru(x)
            last = out[torch.arange(x.shape[0]), lengths - 1]
            return self.head(last)

        def predict_slot_probs(self, track_rel, start_slot, n=N_SLOTS):
            """Probabilities over absolute slots for one track (frames x 2, slot units)."""
            x = torch.zeros(1, MAX_LEN, 2)
            f = min(MAX_LEN, len(track_rel))
            x[0, :f] = torch.as_tensor(np.asarray(track_rel[:f], np.float32))
            with torch.no_grad():
                logits = self(x, torch.tensor([f]))[0].numpy()
            p = np.zeros(n)
            for s in range(n):
                if s != start_slot:
                    p[s] = np.exp(logits[s - start_slot + n - 1] - logits.max())
            return p / p.sum()


def train(epochs=15, train_count=20000, test_count=2000, frac=0.3, seed=0, out=None):
    if torch is None:
        raise RuntimeError('PyTorch is not installed; world model B is unavailable.')
    rng = np.random.default_rng(seed)
    torch.manual_seed(seed)
    Xtr, Ltr, Ytr = (torch.as_tensor(a) for a in make_dataset(rng, train_count, frac))
    Xte, Lte, Yte = (torch.as_tensor(a) for a in make_dataset(rng, test_count, frac))
    model = DestinationGRU()
    opt = torch.optim.Adam(model.parameters(), lr=3e-3)
    loss_fn = nn.CrossEntropyLoss()
    for ep in range(epochs):
        perm = torch.randperm(train_count)
        for b in range(0, train_count, 256):
            idx = perm[b:b + 256]
            loss = loss_fn(model(Xtr[idx], Ltr[idx]), Ytr[idx])
            opt.zero_grad()
            loss.backward()
            opt.step()
        with torch.no_grad():
            acc = (model(Xte, Lte).argmax(1) == Yte).float().mean().item()
        print(f'epoch {ep + 1:2d}  loss {loss.item():.3f}  test top-1 {acc:.3f}')
    if out:
        torch.save(model.state_dict(), out)
    return model, acc


def main(argv=None):
    ap = argparse.ArgumentParser()
    ap.add_argument('--epochs', type=int, default=15)
    ap.add_argument('--frac', type=float, default=0.3, help='observed fraction of the swap')
    ap.add_argument('--out', default=None, help='save state_dict here')
    a = ap.parse_args(argv)
    acc_a = model_a_accuracy(np.random.default_rng(1), frac=a.frac)
    print(f'model A (constant velocity) partner accuracy at {a.frac:.0%} observed: {acc_a:.3f}')
    if torch is None:
        print('PyTorch not installed: skipping model B.')
        return
    _, acc_b = train(a.epochs, frac=a.frac, out=a.out)
    print(f'model B (GRU) partner accuracy at {a.frac:.0%} observed: {acc_b:.3f}')


if __name__ == '__main__':
    main()
