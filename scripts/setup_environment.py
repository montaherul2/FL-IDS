from pathlib import Path
import sys

sys.path.insert(0, str(Path(__file__).resolve().parents[1] / "src"))

from flids.runtime import (
    hardware_summary,
    print_hardware_summary,
    validate_device,
    validate_training_device,
)


def main() -> int:
    device, summary = validate_device("auto")
    print_hardware_summary(summary)
    validation = validate_training_device(device)
    print("MLP/optimizer validation:", validation)
    if not validation["mlp_forward_backward_optimizer"]:
        raise RuntimeError("Training device validation failed.")
    return 0


if __name__ == "__main__":
    raise SystemExit(main())
