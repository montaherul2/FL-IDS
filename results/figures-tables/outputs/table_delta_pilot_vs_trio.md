# Pilot (2 datasets) vs trio (3 datasets), 3 seeds — delta table

Delta = trio − pilot (macro-F1 mean across 3 seeds). A negative delta means the trio run scored lower on that dataset. FPR and F1 benign are carried alongside macro-F1: on DIAD's ~98%%-attack test set a macro-F1 gain can hide a collapsing benign class.

| Experiment | Dataset | Pilot macro-F1 | Trio macro-F1 | Δ macro-F1 | Pilot FPR | Trio FPR | Δ FPR | Pilot F1 benign | Trio F1 benign | Δ F1 benign |
|---|---|---:|---:|---:|---:|---:|---:|---:|---:|---:|
| Centralized | CICIoT2023 | 0.8416 | 0.8593 | +0.0177 | 0.0094 | 0.0288 | +0.0193 | 0.6944 | 0.7279 | +0.0335 |
| FedAvg IID | CICIoT2023 | 0.8451 | 0.8624 | +0.0173 | 0.0153 | 0.0443 | +0.0290 | 0.7009 | 0.7337 | +0.0328 |
| FedAvg non-IID | CICIoT2023 | 0.8429 | 0.8592 | +0.0163 | 0.0126 | 0.2368 | +0.2242 | 0.6969 | 0.7258 | +0.0289 |
| FedProx non-IID | CICIoT2023 | 0.8434 | 0.8570 | +0.0137 | 0.0189 | 0.2182 | +0.1993 | 0.6976 | 0.7217 | +0.0241 |
| FedAvg dataset-based | CICIoT2023 | 0.5041 | 0.2318 | -0.2723 | 0.8423 | 0.7636 | -0.0787 | 0.0656 | 0.0162 | -0.0494 |
| Local client 0 | CICIoT2023 | 0.8438 | 0.7804 | -0.0634 | 0.0146 | 0.0697 | +0.0551 | 0.6985 | 0.5868 | -0.1117 |
| Local client 1 | CICIoT2023 | 0.8490 | 0.8467 | -0.0023 | 0.0886 | 0.0358 | -0.0529 | 0.7077 | 0.7038 | -0.0039 |
| Local client 2 | CICIoT2023 | — | 0.8024 | — | — | 0.4816 | — | — | 0.6128 | — |
| Cross DataSense 2025→CICIoT2023 | CICIoT2023 | — | 0.0185 | — | — | 0.9312 | — | — | 0.0034 | — |
| Cross DIAD 2024→CICIoT2023 | CICIoT2023 | 0.4937 | 0.4937 | +0.0001 | 1.0000 | 1.0000 | +0.0000 | 0.0000 | 0.0000 | +0.0000 |
| Centralized | DIAD 2024 | 0.5781 | 0.6028 | +0.0247 | 0.1279 | 0.7926 | +0.6647 | 0.2068 | 0.2164 | +0.0096 |
| FedAvg IID | DIAD 2024 | 0.5720 | 0.6019 | +0.0300 | 0.1440 | 0.7950 | +0.6510 | 0.1969 | 0.2147 | +0.0178 |
| FedAvg non-IID | DIAD 2024 | 0.5693 | 0.5062 | -0.0630 | 0.1444 | 0.9887 | +0.8443 | 0.1931 | 0.0198 | -0.1732 |
| FedProx non-IID | DIAD 2024 | 0.5636 | 0.4974 | -0.0662 | 0.1518 | 0.9988 | +0.8470 | 0.1845 | 0.0023 | -0.1822 |
| FedAvg dataset-based | DIAD 2024 | 0.5240 | 0.5081 | -0.0160 | 0.9253 | 0.9664 | +0.0411 | 0.0640 | 0.0311 | -0.0328 |
| Local client 0 | DIAD 2024 | 0.5750 | 0.5035 | -0.0715 | 0.1467 | 0.5837 | +0.4370 | 0.2015 | 0.0936 | -0.1079 |
| Local client 1 | DIAD 2024 | 0.5568 | 0.4992 | -0.0576 | 0.4253 | 0.3013 | -0.1240 | 0.1506 | 0.1183 | -0.0323 |
| Local client 2 | DIAD 2024 | — | 0.4964 | — | — | 1.0000 | — | — | 0.0000 | — |
| Cross CICIoT2023→DIAD 2024 | DIAD 2024 | 0.4964 | 0.4964 | +0.0000 | 1.0000 | 1.0000 | +0.0000 | 0.0000 | 0.0000 | +0.0000 |
| Cross DataSense 2025→DIAD 2024 | DIAD 2024 | — | 0.1658 | — | — | 0.0947 | — | — | 0.0347 | — |
| Centralized | DataSense 2025 | — | 0.7215 | — | — | 0.0068 | — | — | 0.7698 | — |
| FedAvg IID | DataSense 2025 | — | 0.6718 | — | — | 0.0025 | — | — | 0.7432 | — |
| FedAvg non-IID | DataSense 2025 | — | 0.6690 | — | — | 0.0027 | — | — | 0.7417 | — |
| FedProx non-IID | DataSense 2025 | — | 0.5883 | — | — | 0.0002 | — | — | 0.7057 | — |
| FedAvg dataset-based | DataSense 2025 | — | 0.4173 | — | — | 0.3367 | — | — | 0.4454 | — |
| Local client 0 | DataSense 2025 | — | 0.6072 | — | — | 0.0482 | — | — | 0.7168 | — |
| Local client 1 | DataSense 2025 | — | 0.6090 | — | — | 0.0006 | — | — | 0.7152 | — |
| Local client 2 | DataSense 2025 | — | 0.4208 | — | — | 0.6667 | — | — | 0.2310 | — |
| Cross CICIoT2023→DataSense 2025 | DataSense 2025 | — | 0.3534 | — | — | 1.0000 | — | — | 0.0000 | — |
| Cross DIAD 2024→DataSense 2025 | DataSense 2025 | — | 0.3481 | — | — | 1.0000 | — | — | 0.0000 | — |
