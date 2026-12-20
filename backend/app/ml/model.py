"""ChessNet: residual CNN with a policy head and a value head (PyTorch)."""
from __future__ import annotations

import torch
import torch.nn as nn
import torch.nn.functional as F

from app.ml.encoding import NUM_PLANES, POLICY_SIZE


class ResBlock(nn.Module):
    def __init__(self, ch: int):
        super().__init__()
        self.c1 = nn.Conv2d(ch, ch, 3, padding=1, bias=False)
        self.b1 = nn.BatchNorm2d(ch)
        self.c2 = nn.Conv2d(ch, ch, 3, padding=1, bias=False)
        self.b2 = nn.BatchNorm2d(ch)

    def forward(self, x):
        y = F.relu(self.b1(self.c1(x)))
        y = self.b2(self.c2(y))
        return F.relu(x + y)


class ChessNet(nn.Module):
    def __init__(self, channels: int = 64, blocks: int = 6, planes: int = NUM_PLANES, policy_size: int = POLICY_SIZE):
        super().__init__()
        self.config = {"channels": channels, "blocks": blocks, "planes": planes, "policy_size": policy_size}
        self.stem = nn.Sequential(
            nn.Conv2d(planes, channels, 3, padding=1, bias=False), nn.BatchNorm2d(channels), nn.ReLU()
        )
        self.tower = nn.Sequential(*[ResBlock(channels) for _ in range(blocks)])
        self.p_conv = nn.Sequential(nn.Conv2d(channels, 16, 1, bias=False), nn.BatchNorm2d(16), nn.ReLU())
        self.p_fc = nn.Linear(16 * 64, policy_size)
        self.v_conv = nn.Sequential(nn.Conv2d(channels, 4, 1, bias=False), nn.BatchNorm2d(4), nn.ReLU())
        self.v_fc1 = nn.Linear(4 * 64, 128)
        self.v_fc2 = nn.Linear(128, 1)

    def forward(self, x):
        h = self.tower(self.stem(x))
        policy_logits = self.p_fc(self.p_conv(h).flatten(1))
        v = F.relu(self.v_fc1(self.v_conv(h).flatten(1)))
        value = torch.tanh(self.v_fc2(v)).squeeze(-1)
        return policy_logits, value
