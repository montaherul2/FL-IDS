import json

import yaml

import scripts.download_datasets as downloader


def test_download_script_uses_configured_kaggle_slug_and_preserves_manifest(
    tmp_path, monkeypatch
):
    data_dir = tmp_path / "data"
    manifest_path = data_dir / "metadata" / "dataset_manifest.json"
    manifest_path.parent.mkdir(parents=True)
    manifest_path.write_text(
        json.dumps({"audit": {"status": "complete"}}), encoding="utf-8"
    )
    config_path = tmp_path / "research.yaml"
    config_path.write_text(
        yaml.safe_dump(
            {
                "project": {"data_dir": str(data_dir)},
                "datasets": {
                    "entries": {
                        "edge_iiotset": {
                            "path": str(tmp_path / "raw" / "edge_iiotset"),
                            "kaggle_slug": "author/edge-dataset",
                        }
                    }
                },
            }
        ),
        encoding="utf-8",
    )
    calls = []

    def fake_acquire(dataset, destination, direct_url=None, kaggle_slug=None):
        calls.append((dataset, destination, direct_url, kaggle_slug))
        return {"dataset": dataset, "status": "downloaded", "files": []}

    monkeypatch.setattr(downloader, "acquire_dataset", fake_acquire)
    monkeypatch.setattr(
        downloader.sys,
        "argv",
        [
            "download_datasets.py",
            "--config",
            str(config_path),
            "--dataset",
            "edge_iiotset",
        ],
    )

    assert downloader.main() == 0
    assert calls == [
        (
            "edge_iiotset",
            str(tmp_path / "raw" / "edge_iiotset"),
            None,
            "author/edge-dataset",
        )
    ]
    manifest = json.loads(manifest_path.read_text(encoding="utf-8"))
    assert manifest["audit"] == {"status": "complete"}
    assert manifest["acquisitions"]["edge_iiotset"]["status"] == "downloaded"
