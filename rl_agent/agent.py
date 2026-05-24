"""
DQN-based Reinforcement Learning agent for adaptive response decisions.
Actions: 0=allow  1=log  2=throttle  3=block
"""

import random
import numpy as np
import torch
import torch.nn as nn
import torch.optim as optim
from collections import deque

from config import (
    RL_STATE_SIZE,
    RL_ACTION_SIZE,
    RL_GAMMA,
    RL_LR,
    RL_EPSILON_START,
    RL_EPSILON_MIN,
    RL_EPSILON_DECAY,
    RL_REPLAY_BUFFER,
)


# =========================
# DQN MODEL
# =========================
class DQN(nn.Module):
    def __init__(self, state_size: int, action_size: int):
        super().__init__()

        self.net = nn.Sequential(
            nn.Linear(state_size, 128),
            nn.ReLU(),

            nn.Linear(128, 64),
            nn.ReLU(),

            nn.Linear(64, action_size)
        )

    def forward(self, x):
        return self.net(x)


# =========================
# RL AGENT
# =========================
class RLAgent:

    def __init__(
        self,
        state_size: int = RL_STATE_SIZE,
        action_size: int = RL_ACTION_SIZE,
        device: str = "cpu",
    ):

        self.state_size = state_size
        self.action_size = action_size
        self.device = device

        self.epsilon = RL_EPSILON_START

        self.policy_net = DQN(state_size, action_size).to(device)
        self.target_net = DQN(state_size, action_size).to(device)

        self.target_net.load_state_dict(self.policy_net.state_dict())
        self.target_net.eval()

        self.optimizer = optim.Adam(self.policy_net.parameters(), lr=RL_LR)

        self.memory = deque(maxlen=RL_REPLAY_BUFFER)

        self.steps = 0
        self.update_every = 100

    # =========================
    # ACTION SELECTION
    # =========================
    def select_action(self, state: np.ndarray) -> int:

        state = np.array(state, dtype=np.float32)

        if random.random() < self.epsilon:
            return random.randrange(self.action_size)

        with torch.no_grad():
            t = torch.tensor(state).unsqueeze(0).to(self.device)
            q_values = self.policy_net(t)
            return int(torch.argmax(q_values, dim=1).item())

    # =========================
    # MEMORY STORAGE
    # =========================
    def store(self, state, action, reward, next_state, done):
        self.memory.append((state, action, reward, next_state, done))

    # =========================
    # TRAIN STEP
    # =========================
    def train_step(self, batch_size: int = 64):

        if len(self.memory) < batch_size:
            return

        batch = random.sample(self.memory, batch_size)

        states, actions, rewards, next_states, dones = zip(*batch)

        states = torch.tensor(np.array(states), dtype=torch.float32).to(self.device)
        actions = torch.tensor(actions, dtype=torch.long).unsqueeze(1).to(self.device)
        rewards = torch.tensor(rewards, dtype=torch.float32).unsqueeze(1).to(self.device)
        next_states = torch.tensor(np.array(next_states), dtype=torch.float32).to(self.device)
        dones = torch.tensor(dones, dtype=torch.float32).unsqueeze(1).to(self.device)

        q_current = self.policy_net(states).gather(1, actions)

        with torch.no_grad():
            q_next = self.target_net(next_states).max(dim=1, keepdim=True).values
            q_target = rewards + RL_GAMMA * q_next * (1 - dones)

        loss = nn.MSELoss()(q_current, q_target)

        self.optimizer.zero_grad()
        loss.backward()
        self.optimizer.step()

        self.steps += 1

        if self.steps % self.update_every == 0:
            self.target_net.load_state_dict(self.policy_net.state_dict())

        self.epsilon = max(RL_EPSILON_MIN, self.epsilon * RL_EPSILON_DECAY)

    # =========================
    # SAVE / LOAD
    # =========================
    def save(self, path: str):
        torch.save({
            "policy": self.policy_net.state_dict(),
            "epsilon": self.epsilon
        }, path)

    def load(self, path: str):
        ckpt = torch.load(path, map_location=self.device)
        self.policy_net.load_state_dict(ckpt["policy"])
        self.target_net.load_state_dict(ckpt["policy"])
        self.epsilon = ckpt.get("epsilon", RL_EPSILON_MIN)