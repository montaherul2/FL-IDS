from pathlib import Path

from scripts import run_pcap_study


def test_run_pcap_study_extracts_both_sources_then_runs_all_stages(
    tmp_path, monkeypatch, capsys
):
    extracted = []
    runs = []

    def fake_extract(dataset, source_root, output_root, label_rules):
        extracted.append((dataset, source_root, output_root, label_rules))
        return {"capture_count": 2, "total_packets": 20}

    def fake_run_stage(config, stage, run_id):
        runs.append((config, stage, run_id))
        return run_id

    monkeypatch.setattr(run_pcap_study, "extract_dataset_pcaps", fake_extract)
    monkeypatch.setattr(run_pcap_study, "run_stage", fake_run_stage)

    results_dir = tmp_path / "results"
    persist_dir = tmp_path / "persist"
    derived_dir = tmp_path / "derived"
    assert run_pcap_study.main([
        "--config", "configs/research_pcap.yaml",
        "--ciciot-root", str(tmp_path / "ciciot"),
        "--edge-root", str(tmp_path / "edge"),
        "--derived-dir", str(derived_dir),
        "--results-dir", str(results_dir),
        "--persist-dir", str(persist_dir),
        "--run-id", "test-run",
    ]) == 0

    assert [item[0] for item in extracted] == ["ciciot2023", "edge_iiotset"]
    assert extracted[0][2] == derived_dir.resolve() / "ciciot2023"
    assert extracted[1][2] == derived_dir.resolve() / "edge_iiotset"
    assert len(runs) == 1
    config, stage, run_id = runs[0]
    assert stage == "all"
    assert run_id == "test-run"
    assert config["datasets"]["entries"]["ciciot2023"]["path"] == str(
        derived_dir.resolve() / "ciciot2023"
    )
    assert config["datasets"]["entries"]["edge_iiotset"]["path"] == str(
        derived_dir.resolve() / "edge_iiotset"
    )
    assert config["project"]["output_dir"] == str(results_dir.resolve())
    assert config["project"]["persist_dir"] == str(persist_dir.resolve())
    assert "Run ID: test-run" in capsys.readouterr().out


def test_run_pcap_study_restores_persisted_run_before_resume(tmp_path, monkeypatch):
    persist_dir = tmp_path / "persist"
    saved_run = persist_dir / "raw" / "resume-me"
    saved_run.mkdir(parents=True)
    (saved_run / "checkpoint.txt").write_text("saved", encoding="utf-8")
    monkeypatch.setattr(
        run_pcap_study,
        "extract_dataset_pcaps",
        lambda *args: {"capture_count": 1, "total_packets": 1},
    )
    run_calls = []
    monkeypatch.setattr(
        run_pcap_study,
        "run_stage",
        lambda config, stage, run_id: run_calls.append((stage, run_id)),
    )

    results_dir = tmp_path / "results"
    assert run_pcap_study.main([
        "--config", "configs/research_pcap.yaml",
        "--ciciot-root", str(tmp_path / "ciciot"),
        "--edge-root", str(tmp_path / "edge"),
        "--derived-dir", str(tmp_path / "derived"),
        "--results-dir", str(results_dir),
        "--persist-dir", str(persist_dir),
        "--resume-run", "resume-me",
    ]) == 0

    restored = results_dir / "raw" / "resume-me" / "checkpoint.txt"
    assert restored.read_text(encoding="utf-8") == "saved"
    assert run_calls == [("all", "resume-me")]
