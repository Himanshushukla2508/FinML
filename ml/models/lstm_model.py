"""
lstm_model.py  -  LSTM ("Long Short-Term Memory").

A neural network that reads the days ONE BY ONE, in order, and keeps a running memory of what it
has seen. After the last day, that memory is turned into one probability.

Input is a SEQUENCE: (examples, 60 days, features).

Settings (step 6 can tune them on the validation data):
  hidden   size of the memory (bigger = can learn more, but also overfits more easily)
  dropout  share of the memory switched off at random while training (fights overfitting)
  lr       learning rate (how big each training step is)
"""
import torch.nn as nn

import config
from ml.models.nn_trainer import train_network

DEFAULT_PARAMS = config.DEFAULT_PARAMS["lstm"]      # the numbers live in config.py


class LSTMNet(nn.Module):
    def __init__(self, n_features, n_steps, hidden=32, dropout=0.3):
        super().__init__()
        self.lstm = nn.LSTM(n_features, hidden, batch_first=True)
        self.dropout = nn.Dropout(dropout)      # randomly switches off part of the memory while training
        self.head = nn.Linear(hidden, 1)        # memory -> one number (the score)

    def forward(self, x):                       # x: (batch, steps, features)
        _, (last_hidden, _) = self.lstm(x)      # the memory after the final step
        return self.head(self.dropout(last_hidden[-1])).squeeze(-1)


def fit_predict(X_tr, y_tr, X_val, y_val, X_te, seed, quick=False, params=None, refit=None):
    """Train the LSTM. Returns {"prob": probabilities for X_te, "predict": function for new inputs}."""
    p = {**DEFAULT_PARAMS, **(params or {})}
    max_epochs = 2 if quick else config.MAX_EPOCHS

    def make_net(n_features, n_steps):
        return LSTMNet(n_features, n_steps, hidden=int(p["hidden"]), dropout=p["dropout"])

    prob, predict = train_network(make_net, X_tr, y_tr, X_val, y_val, X_te, seed, max_epochs, refit, lr=p["lr"])
    return {"prob": prob, "predict": predict}
