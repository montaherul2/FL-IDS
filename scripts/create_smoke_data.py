from pathlib import Path
import sys

import numpy as np
import pandas as pd

ROOT = Path(__file__).resolve().parents[1]
OUTPUT = ROOT / "data" / "smoke" / "synthetic_iot.csv"


def main() -> int:
    rng = np.random.default_rng(2026)
    count = 800
    labels = np.tile(np.array(["benign", "attack"]), count // 2)
    rng.shuffle(labels)
    attack = labels == "attack"
    frame = pd.DataFrame({
        "flow_duration": rng.lognormal(1.0 + attack * 0.5, 0.7, count),
        "rate": rng.lognormal(2.0 + attack * 0.7, 0.8, count),
        "syn_flag_number": np.clip(
            rng.binomial(1, np.where(attack, 0.65, 0.15)), 0, 1
        ).astype(float),
        "protocol_type": rng.choice(
            np.array(["tcp", "udp", "icmp"]), size=count, p=[0.6, 0.3, 0.1]
        ),
        "source_ip": [f"192.0.2.{index % 255}" for index in range(count)],
        "label": labels,
    })
    frame.loc[5, "rate"] = np.inf
    frame.loc[7, "flow_duration"] = np.nan
    frame = pd.concat([frame, frame.iloc[[0]]], ignore_index=True)
    OUTPUT.parent.mkdir(parents=True, exist_ok=True)
    frame.to_csv(OUTPUT, index=False)
    print(f"Generated {len(frame)} synthetic rows at {OUTPUT}")
    return 0


if __name__ == "__main__":
    raise SystemExit(main())
