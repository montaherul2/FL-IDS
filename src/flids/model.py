from __future__ import annotations

from collections.abc import Sequence

import torch
from torch import nn


class MLP(nn.Module):
    def __init__(
        self,
        input_dim: int,
        hidden_dimensions: Sequence[int] = (128, 64),
        dropout: float = 0.2,
    ) -> None:
        super().__init__()
        if input_dim < 1:
            raise ValueError("input_dim must be positive.")
        if not hidden_dimensions or any(int(width) < 1 for width in hidden_dimensions):
            raise ValueError("hidden_dimensions must contain positive widths.")
        if not 0.0 <= dropout < 1.0:
            raise ValueError("dropout must be in [0, 1).")
        layers: list[nn.Module] = []
        width = input_dim
        for hidden in hidden_dimensions:
            layers.extend((nn.Linear(width, int(hidden)), nn.ReLU(), nn.Dropout(dropout)))
            width = int(hidden)
        layers.append(nn.Linear(width, 2))
        self.network = nn.Sequential(*layers)

    def forward(self, inputs: torch.Tensor) -> torch.Tensor:
        return self.network(inputs)


def build_model(
    input_dim: int,
    hidden_dimensions: Sequence[int] = (128, 64),
    dropout: float = 0.2,
) -> MLP:
    return MLP(input_dim, hidden_dimensions, dropout)


def serialized_state_size_bytes(model_or_state: nn.Module | dict[str, torch.Tensor]) -> int:
    state = model_or_state.state_dict() if isinstance(model_or_state, nn.Module) else model_or_state
    return sum(tensor.numel() * tensor.element_size() for tensor in state.values())
