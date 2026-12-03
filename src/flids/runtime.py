from __future__ import annotations

import os
import platform
import shutil
import sys
from pathlib import Path
from typing import Any

import psutil
import torch
from torch import nn


def runtime_platform() -> str:
    if os.environ.get("COLAB_RELEASE_TAG") or "google.colab" in sys.modules:
        return "colab"
    if os.environ.get("KAGGLE_KERNEL_RUN_TYPE") or Path("/kaggle/input").is_dir():
        return "kaggle"
    return "local"


def hardware_summary(requested_device: str = "auto") -> dict[str, Any]:
    cuda_available = bool(torch.cuda.is_available())
    if requested_device == "auto":
        device = torch.device("cuda" if cuda_available else "cpu")
    elif requested_device.startswith("cuda") and not cuda_available:
        device = torch.device("cpu")
    else:
        device = torch.device(requested_device)
    gpu = None
    gpu_memory = None
    if cuda_available:
        try:
            index = torch.cuda.current_device()
            gpu = torch.cuda.get_device_name(index)
            gpu_memory = int(torch.cuda.get_device_properties(index).total_memory)
        except (RuntimeError, AssertionError):
            cuda_available = False
            device = torch.device("cpu")
    root = Path.cwd().anchor or "."
    return {
        "platform": runtime_platform(),
        "os": platform.platform(),
        "python": platform.python_version(),
        "cpu_model": platform.processor() or platform.machine(),
        "cpu_cores_logical": psutil.cpu_count(logical=True),
        "cpu_cores_physical": psutil.cpu_count(logical=False),
        "ram_total_bytes": int(psutil.virtual_memory().total),
        "ram_available_bytes": int(psutil.virtual_memory().available),
        "disk_free_bytes": int(shutil.disk_usage(root).free),
        "cuda_available": cuda_available,
        "requested_device": requested_device,
        "cuda_version": torch.version.cuda,
        "torch_version": torch.__version__,
        "device": str(device),
        "gpu_name": gpu,
        "gpu_memory_total_bytes": gpu_memory,
        "gpu_memory_allocated_bytes": (
            int(torch.cuda.memory_allocated()) if cuda_available else None
        ),
        "gpu_memory_reserved_bytes": (
            int(torch.cuda.memory_reserved()) if cuda_available else None
        ),
    }


def print_hardware_summary(summary: dict[str, Any]) -> None:
    print("Runtime hardware")
    for key, value in summary.items():
        if key.endswith("_bytes") and value is not None:
            print(f"  {key}: {value / (1024 ** 3):.2f} GiB")
        else:
            print(f"  {key}: {value}")


def validate_device(device_name: str = "auto") -> tuple[torch.device, dict[str, Any]]:
    summary = hardware_summary(device_name)
    device = torch.device(summary["device"])
    try:
        probe = torch.ones((4, 4), device=device, requires_grad=True)
        (probe @ probe).sum().backward()
        if device.type == "cuda":
            torch.cuda.synchronize(device)
    except (RuntimeError, AssertionError) as error:
        if device.type != "cuda":
            raise RuntimeError(f"Selected device {device} failed validation: {error}") from error
        summary["cuda_validation_error"] = str(error)
        summary["device"] = "cpu"
        device = torch.device("cpu")
    return device, summary


def validate_training_device(device: torch.device) -> dict[str, Any]:
    model = nn.Sequential(nn.Linear(4, 8), nn.ReLU(), nn.Linear(8, 2)).to(device)
    optimizer = torch.optim.SGD(model.parameters(), lr=0.01)
    features = torch.ones((8, 4), device=device)
    labels = torch.tensor([0, 1] * 4, device=device)
    optimizer.zero_grad(set_to_none=True)
    loss = nn.CrossEntropyLoss()(model(features), labels)
    loss.backward()
    optimizer.step()
    result = {
        "device": str(device),
        "mlp_forward_backward_optimizer": bool(torch.isfinite(loss).item()),
        "model_parameter_device": str(next(model.parameters()).device),
        "loss": float(loss.detach().cpu()),
    }
    if device.type == "cuda":
        torch.manual_seed(31)
        cpu_model = nn.Sequential(nn.Linear(4, 8), nn.ReLU(), nn.Linear(8, 2)).cpu().eval()
        gpu_model = nn.Sequential(nn.Linear(4, 8), nn.ReLU(), nn.Linear(8, 2)).to(device).eval()
        gpu_model.load_state_dict(cpu_model.state_dict())
        probe = torch.randn(32, 4)
        with torch.inference_mode():
            cpu_output = cpu_model(probe)
            gpu_output = gpu_model(probe.to(device)).float().cpu()
        result["cpu_gpu_forward_close"] = bool(
            torch.allclose(cpu_output, gpu_output, atol=1e-4, rtol=1e-4)
        )
        if not result["cpu_gpu_forward_close"]:
            raise RuntimeError("CPU and CUDA smoke outputs exceeded the FP32 tolerance.")
        precision = "bf16" if torch.cuda.is_bf16_supported() else "fp16"
        dtype = torch.bfloat16 if precision == "bf16" else torch.float16
        with torch.inference_mode(), torch.autocast(device_type="cuda", dtype=dtype):
            amp_output = gpu_model(probe.to(device)).float().cpu()
        difference = (amp_output - cpu_output).abs()
        result["mixed_precision"] = precision
        result["mixed_precision_finite"] = bool(torch.isfinite(amp_output).all())
        result["mixed_precision_max_abs_difference"] = float(difference.max())
        result["mixed_precision_prediction_mismatches"] = int(
            (amp_output.argmax(1) != cpu_output.argmax(1)).sum()
        )
        result["mixed_precision_safe"] = bool(
            result["mixed_precision_finite"]
            and result["mixed_precision_max_abs_difference"] <= 0.1
            and result["mixed_precision_prediction_mismatches"] <= 1
        )
    else:
        result["cpu_gpu_forward_close"] = None
        result["mixed_precision"] = "not applicable"
        result["mixed_precision_safe"] = False
    return result


def preferred_precision(device: torch.device, configured: str = "auto") -> str:
    if configured in {"fp32", "fp16", "bf16"}:
        if device.type != "cuda" and configured != "fp32":
            return "fp32"
        if configured == "bf16" and not torch.cuda.is_bf16_supported():
            return "fp16" if device.type == "cuda" else "fp32"
        return configured
    if device.type != "cuda":
        return "fp32"
    return "bf16" if torch.cuda.is_bf16_supported() else "fp16"
