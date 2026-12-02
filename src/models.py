import torch.nn as nn


class MLP(nn.Module):
    def __init__(self, input_dim: int) -> None:
        super().__init__()
        self.network = nn.Sequential(
            nn.Linear(input_dim, 128),
            nn.ReLU(),
            nn.Dropout(p=0.2),
            nn.Linear(128, 64),
            nn.ReLU(),
            nn.Dropout(p=0.2),
            nn.Linear(64, 2),
        )

    def forward(self, inputs):
        return self.network(inputs)


class CNN1D(nn.Module):
    def __init__(self) -> None:
        super().__init__()
        self.network = nn.Sequential(
            nn.Conv1d(in_channels=1, out_channels=32, kernel_size=3, padding=1),
            nn.ReLU(),
            nn.Conv1d(in_channels=32, out_channels=64, kernel_size=3, padding=1),
            nn.ReLU(),
            nn.AdaptiveMaxPool1d(1),
            nn.Flatten(),
            nn.Linear(64, 2),
        )

    def forward(self, inputs):
        return self.network(inputs)


def build_model(model_name: str, input_dim: int) -> nn.Module:
    normalized_name = model_name.strip().lower()
    if input_dim <= 0:
        raise ValueError("input_dim must be a positive integer")
    if normalized_name == "mlp":
        return MLP(input_dim)
    if normalized_name == "cnn1d":
        return CNN1D()
    raise ValueError(f"Unknown model: {model_name!r}. Expected 'mlp' or 'cnn1d'.")


def count_parameters(model: nn.Module) -> int:
    return sum(parameter.numel() for parameter in model.parameters() if parameter.requires_grad)
