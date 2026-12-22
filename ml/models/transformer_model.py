"""
transformer_model.py  -  a small Transformer.

Instead of reading day by day, it looks at ALL days at once and learns which days matter for
which other days ("attention"). Because it sees everything at once it has no sense of order, so we
add a learned "position" vector to every day to tell it which day is which.

Input is a SEQUENCE: (examples, 60 days, features).

Settings (step 6 can tune them on the validation data):
  d_model  size of the vector that describes one day
  layers   how many attention layers are stacked
  dropout  share of values switched off at random while training (fights overfitting)
  lr       learning rate
"""
import torch
import torch.nn as nn

import config
from ml.models.nn_trainer import train_network

DEFAULT_PARAMS = config.DEFAULT_PARAMS["transformer"]   # the numbers live in config.py


class TransformerNet(nn.Module):
    def __init__(self, n_features, n_steps, d_model=32, layers=2, dropout=0.2):
        super().__init__()
        self.embed = nn.Linear(n_features, d_model)                        # each day -> a vector
        self.position = nn.Parameter(torch.zeros(1, n_steps, d_model))     # learned "which day is this"
        layer = nn.TransformerEncoderLayer(d_model=d_model, nhead=4, dim_feedforward=2 * d_model,
                                           dropout=dropout, batch_first=True)
        self.encoder = nn.TransformerEncoder(layer, num_layers=layers, enable_nested_tensor=False)
        self.dropout = nn.Dropout(dropout)
        self.head = nn.Linear(d_model, 1)

    def forward(self, x):
        h = self.encoder(self.embed(x) + self.position)
        return self.head(self.dropout(h.mean(dim=1))).squeeze(-1)         # average over all days


def fit_predict(X_tr, y_tr, X_val, y_val, X_te, seed, quick=False, params=None, refit=None):
    """Train the Transformer. Returns {"prob": probabilities for X_te, "predict": function for new inputs}."""
    p = {**DEFAULT_PARAMS, **(params or {})}
    max_epochs = 2 if quick else config.MAX_EPOCHS

    def make_net(n_features, n_steps):
        return TransformerNet(n_features, n_steps, d_model=int(p["d_model"]), layers=int(p["layers"]),
                              dropout=p["dropout"])

    prob, predict = train_network(make_net, X_tr, y_tr, X_val, y_val, X_te, seed, max_epochs, refit, lr=p["lr"])
    return {"prob": prob, "predict": predict}
