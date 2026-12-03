import numpy as np
import pytest
import torch

from flids.config import load_config
from flids.experiments import estimate_workload
from flids.federated import fedavg, proximal_objective, run_federated
from flids.model import build_model
from flids.runtime import validate_device, validate_training_device
from flids.training import evaluate_model, train_model


def test_fedavg_is_sample_weighted():
    states = [
        {"weight": torch.tensor([1.0, 2.0])},
        {"weight": torch.tensor([3.0, 4.0])},
    ]
    result = fedavg(states, [1, 3])
    assert torch.allclose(result["weight"], torch.tensor([2.5, 3.5]))


def test_fedprox_objective_uses_global_reference():
    task = torch.tensor(2.0)
    params = {"w": torch.tensor([3.0])}
    global_params = {"w": torch.tensor([1.0])}
    value = proximal_objective(task, params, global_params, 0.2)
    assert torch.isclose(value, torch.tensor(2.4))


def test_workload_estimate_counts_training_rows_and_enabled_runs():
    config = load_config("configs/smoke.yaml")
    estimate = estimate_workload(config, {"synthetic_iot": 1000})
    assert estimate["estimated_training_runs"] == 8
    assert estimate["estimated_training_examples_processed"] == 7000
    assert estimate["sample_counts_used_for_estimate"] == {"synthetic_iot": 1000}


def test_model_training_and_metric_evaluation_on_cpu():
    config = load_config("configs/smoke.yaml")
    config["environment"]["device"] = "cpu"
    device = torch.device("cpu")
    X = np.random.default_rng(3).normal(size=(40, 4)).astype(np.float32)
    y = np.tile([0, 1], 20)
    model = build_model(4, [8, 4], 0.1)
    trained, telemetry = train_model(model, X, y, config, device, 1, 19)
    metrics, prediction, probability = evaluate_model(trained, X, y, device)
    assert prediction.shape == (40,)
    assert probability.shape == (40,)
    assert 0.0 <= metrics["macro_f1"] <= 1.0
    assert telemetry["effective_batch_size"] == config["training"]["batch_size"]
    assert telemetry["precision"] == "fp32"


def test_small_federated_round_and_checkpoint_resume(tmp_path):
    config = load_config("configs/smoke.yaml")
    config["environment"]["device"] = "cpu"
    config["federated"]["rounds"] = 1
    config["federated"]["local_epochs"] = 1
    X = np.random.default_rng(8).normal(size=(32, 4)).astype(np.float32)
    y = np.tile([0, 1], 16)
    clients = [(X[:16], y[:16]), (X[16:], y[16:])]
    checkpoint = tmp_path / "checkpoint.pt"
    model = build_model(4, [8, 4], 0.1)
    trained, history, comm = run_federated(
        model, clients, X, y, config, torch.device("cpu"),
        "fedprox", 8, checkpoint, resume=False,
    )
    assert checkpoint.is_file()
    assert len(history) == 1
    assert comm["total_communication_bytes"] > 0
    resumed, resumed_history, _ = run_federated(
        build_model(4, [8, 4], 0.1), clients, X, y, config, torch.device("cpu"),
        "fedprox", 8, checkpoint, resume=True,
    )
    assert len(resumed_history) == 1
    assert all(torch.equal(a, b) for a, b in zip(
        trained.state_dict().values(), resumed.state_dict().values()
    ))


def test_federated_convergence_check_survives_first_window():
    """Regression test: the post-round convergence check must not crash.

    With patience=5 the check compares each patience-sized window of val
    macro-F1 against the best score before it. The first window has no
    earlier scores, so the loop must start at the second window; starting
    at patience called max() on the empty slice scores[:0] and crashed
    with "max() iterable argument is empty" after a 20-round Kaggle pilot
    run (val macro-F1 0.6493 -> best 0.6793 at round 12) had finished all
    its rounds. Six rounds is the smallest run that reaches the check.
    """
    config = load_config("configs/smoke.yaml")
    config["environment"]["device"] = "cpu"
    config["federated"]["rounds"] = 6
    config["federated"]["local_epochs"] = 1
    X = np.random.default_rng(8).normal(size=(32, 4)).astype(np.float32)
    y = np.tile([0, 1], 16)
    clients = [(X[:16], y[:16]), (X[16:], y[16:])]
    model = build_model(4, [8, 4], 0.1)
    _, history, comm = run_federated(
        model, clients, X, y, config, torch.device("cpu"),
        "fedavg", 8, None, resume=False,
    )
    assert len(history) == 6
    assert comm["rounds_to_convergence"] is None or isinstance(
        comm["rounds_to_convergence"], int
    )


def test_runtime_device_validation_and_mlp_optimizer():
    device, summary = validate_device("auto")
    validation = validate_training_device(device)
    assert device.type in {"cpu", "cuda"}
    assert "ram_total_bytes" in summary
    assert validation["mlp_forward_backward_optimizer"]
