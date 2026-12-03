# DataSense semantic mapping — Option B (3 Dec 2026)

Decision B, taken 3 Dec 2026 (user-delegated: "jeta best ota tmi naw"):
semantic mapping + full disclosure, trio run alongside the 2-dataset
control. Implemented in `src/flids/data.py` (alias table) in this copy
only — the `fix/` working copy is untouched. Validated by the
framework's own audit stage (`configs/pilot-trio.yaml --stage audit`,
run 3 Dec 2026 ~20:41 UTC): **cross_dataset_compatible: true**.

## The mapping (all verified from the real frozen splits on disk)

DataSense columns are 1-second window aggregates over the 1sec window
only (train 159,033 rows, 0 nulls in every mapped column). Verdicts:
STRONG = same statistic, only the unit (window vs flow) differs.
DEFENSIBLE = same idea, meaning shifts a bit. WEAK = window count
standing in for a flow count. DERIVED = must be computed from other
columns. DROPPED = no honest counterpart in the frozen splits.

| Canonical feature | DataSense source column | Verdict |
|---|---|---|
| packet_length_mean | network_packet-size_avg | Strong |
| packet_length_std | network_packet-size_std_deviation | Strong |
| packet_length_min | network_packet-size_min | Strong |
| packet_length_max | network_packet-size_max | Strong |
| flow_iat_mean | network_time-delta_avg | Defensible |
| flow_iat_std | network_time-delta_std_deviation | Defensible |
| ack_count | network_tcp-flags-ack_count | Defensible |
| syn_count | network_tcp-flags-syn_count | Defensible |
| fin_count | network_tcp-flags-fin_count | Defensible |
| rst_count | network_tcp-flags-rst_count | Defensible |
| psh_count | network_tcp-flags-psh_count | Defensible |
| urg_count | network_tcp-flags-urg_count | Defensible |
| total_fwd_packets | network_packets_src_count | Weak |
| total_bwd_packets | network_packets_dst_count | Weak |
| flow_packets_per_s | network_packets_all_count / window length | Derived — NOT implemented |
| flow_bytes_per_s | network_ip-length_avg × packets_all_count / window length | Derived, approximate — NOT implemented |
| total_fwd_bytes | network_ip-length_avg × packets_src_count | Derived, approximate — NOT implemented |
| total_bwd_bytes | network_ip-length_avg × packets_dst_count | Derived, approximate — NOT implemented |
| flow_duration | timestamp_end − timestamp_start | DROPPED |
| protocol, src_port, dst_port | network_protocols_all, network_ports_src/dst | No clean map — lists of values in a window, not one value per flow |
| fwd/bwd_packet_length_mean, fwd/bwd_iat_mean/std | — | No counterpart — DataSense never splits by direction |
| active_mean, idle_mean | — | No counterpart |

14 of 28 canonical features map directly (4 strong, 8 defensible,
2 weak). The 4 derived features are NOT in the code: the alias table
can only map an existing column 1:1, it cannot compute a value from
other columns — and none of them would intersect with CICIoT2023
anyway (see below). Their formulas are recorded here so a future
derivation step can pick them up if ever needed. Nothing was
zero-filled to force the trio.

## The honest result: the trio trains on flag counts only

This is the part that matters, and it is thinner than the "~18/28"
headline suggests. The audit (real splits, all three datasets) says:

- CICIoT2023 maps 28 canonical features; DIAD maps 68; DataSense
  now maps 14.
- 3-way shared (name-based): **ack_count, fin_count, rst_count,
  syn_count, urg_count** — 5 names, all flag counts.
- Confirmed for training: **[ack_count, fin_count, rst_count,
  syn_count]** — urg_count is excluded because it is constant 0 in
  all 210,000 DIAD train rows (it IS populated in CICIoT2023 and
  DataSense, but a constant in one client carries no signal).
- **cross_dataset_compatible: true** — the gate accepts the trio.

Why so thin: CICIoT2023 has no packet-length or flow-IAT columns at
all, and no total_fwd/bwd_packets columns, so DataSense's strong
packet_length_* and flow_iat_* mappings have nothing to intersect
with. And flow_duration — which the 2-dataset control has — drops out
of the trio because DataSense has no timestamps in the frozen splits
(they live only in the raw CSVs; reprocessing raw data is out of
scope for this step). So the trio has 4 usable features where the
2-dataset control has 5. That is the honest result of the mapping,
not a bug, and it must not be widened by zero-filling or by
inventing features. If the trio-vs-control comparison shows the
mapping hurt, the paper says so.

## Window-vs-flow disclosure (for the paper's methods section)

> DataSense is a window-aggregated dataset, not a flow dataset. Each
> of its records summarises all traffic in a one-second window, while
> CICIoT2023 and DIAD records describe single flows. We map DataSense
> window aggregates onto per-flow canonical features semantically:
> packet-size statistics onto packet-length statistics, time-delta
> statistics onto flow inter-arrival statistics, and per-flag packet
> counts onto per-flow flag counts. These are the same statistic
> families, but they measure different things — for example,
> `network_tcp-flags-syn_count` counts SYN packets across many flows
> in one window (mean 1,041 in the training split), while `syn_count`
> counts SYNs in a single flow (mean 7.1 in DIAD, 0.3 in
> CICIoT2023). Feature scales therefore differ sharply between
> clients; each client's scaler is fit on its own training split
> only, so the scale gap is handled numerically, but the semantic gap
> remains and is disclosed here. `flow_duration` has no DataSense
> counterpart in the released splits (no timestamps) and is dropped
> from the trio, leaving four shared features, all TCP flag counts.
> We run the same federated setup on CICIoT2023+DIAD alone as a
> control: if the trio and the control disagree, we report the
> disagreement rather than the trio result alone.

## Small print (checked, 3 Dec 2026)

- `network_time-delta_avg` has a minimum of −1e-06 (a rounding
  artefact in the source data); it is carried as-is, not cleaned.
- DIAD `urg_count` is 0 in all 210,000 train rows — verified again
  here, same as the pilot-2dataset audit.
- DataSense flag-count means (~800–1,400) vs DIAD/CICIoT2023
  (~0–7) is the window-vs-flow difference in numbers, not an error.
- Judge everything by macro-F1, never accuracy (DIAD train is
  95.7% dos_ddos, 1.4% benign).
- Audit run: `results/pilot-trio/raw/20261203T204146Z-f6229f97/
  dataset_audit.json`, report at
  `results/pilot-trio/reports/dataset_profile.md`. Audit took 57 s,
  peak RSS ~2.0 GiB. Tests: 21 passed, same as the untouched `fix/`
  copy (no regressions).
- NO training was run in this step. The trio trains only after the
  2-dataset pilot finishes and the coordinator says so.
