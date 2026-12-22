"""
nn_trainer.py  -  the training loop shared by the LSTM and the Transformer.

How a neural network learns (very short):
  1. It makes a guess for a batch of examples.
  2. We measure how wrong it was (the "loss").
  3. The optimizer nudges all the network's numbers a little to be less wrong.
  Repeat for many "epochs" (one epoch = one pass over all training examples).

We watch the loss on the VALIDATION data after every epoch. When it has not improved for
`PATIENCE` epochs we stop (early stopping) and go back to the best version.
"""
import numpy as np
import torch
import torch.nn as nn
from torch.utils.data import DataLoader, TensorDataset

import config

DEVICE = "cuda" if torch.cuda.is_available() else "cpu"


def _tensor(a):
    return torch.as_tensor(np.asarray(a), dtype=torch.float32, device=DEVICE)


def _train_epochs(net, loader, optimizer, loss_fn):
    """One pass over the training examples."""
    net.train()
    for xb, yb in loader:
        optimizer.zero_grad()
        loss_fn(net(xb), yb).backward()
        nn.utils.clip_grad_norm_(net.parameters(), config.GRAD_CLIP)   # no giant steps
        optimizer.step()


def _predict(net, X):
    """Probabilities (0..1) for X, in chunks so memory stays small."""
    net.eval()
    with torch.no_grad():
        chunks = [torch.sigmoid(net(_tensor(X[i:i + 1024]))).cpu().numpy()
                  for i in range(0, len(X), 1024)]
    return np.concatenate(chunks)


def train_network(make_net, X_tr, y_tr, X_val, y_val, X_te, seed, max_epochs, refit=None, lr=1e-3):
    """
    make_net: a function (n_features, n_steps) -> a new untrained network.
    lr: learning rate = how big each nudge is.
    Returns (probabilities for X_te, a predict function that works on any new input).
    """
    refit = config.REFIT_ON_FULL if refit is None else refit
    loss_fn = nn.BCEWithLogitsLoss()

    def new_network():
        torch.manual_seed(seed)
        np.random.seed(seed)
        net = make_net(X_tr.shape[2], X_tr.shape[1]).to(DEVICE)
        optimizer = torch.optim.AdamW(net.parameters(), lr=lr, weight_decay=1e-3)
        return net, optimizer

    # ---- Round 1: train with early stopping to find the best number of epochs
    net, optimizer = new_network()
    loader = DataLoader(TensorDataset(_tensor(X_tr), _tensor(y_tr)), batch_size=256, shuffle=True)
    Xv, yv = _tensor(X_val), _tensor(y_val)

    best_loss, best_state, best_epoch, waited = float("inf"), None, 1, 0
    for epoch in range(1, max_epochs + 1):
        _train_epochs(net, loader, optimizer, loss_fn)
        net.eval()
        with torch.no_grad():
            val_loss = loss_fn(net(Xv), yv).item()
        if val_loss < best_loss - 1e-4:                   # still improving
            best_loss, best_epoch, waited = val_loss, epoch, 0
            best_state = {k: v.detach().clone() for k, v in net.state_dict().items()}
        else:
            waited += 1
            if waited >= config.PATIENCE:                 # stop early
                break

    if best_state is not None:
        net.load_state_dict(best_state)

    # ---- Round 2 (optional): train a fresh network on ALL training rows for best_epoch epochs
    if refit:
        net, optimizer = new_network()
        X_all = np.concatenate([X_tr, X_val])
        y_all = np.concatenate([y_tr, y_val])
        loader = DataLoader(TensorDataset(_tensor(X_all), _tensor(y_all)), batch_size=256, shuffle=True)
        for _ in range(best_epoch):
            _train_epochs(net, loader, optimizer, loss_fn)

    return _predict(net, X_te), (lambda X: _predict(net, X))
