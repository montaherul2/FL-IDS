import numpy as np

from flids.metrics import binary_metrics
from flids.partitions import partition_indices


def test_partitioning_is_complete_deterministic_and_non_overlapping():
    labels = np.tile([0, 1], 100)
    first = partition_indices(labels, 4, "dirichlet", seed=11, alpha=0.2)
    second = partition_indices(labels, 4, "dirichlet", seed=11, alpha=0.2)
    assert all(np.array_equal(left, right) for left, right in zip(first, second))
    combined = np.concatenate(first)
    assert len(combined) == len(labels)
    assert np.array_equal(np.sort(combined), np.arange(len(labels)))


def test_iid_partitions_have_similar_class_proportions():
    labels = np.tile([0] * 80 + [1] * 20, 4)
    parts = partition_indices(labels, 4, "iid", seed=2)
    proportions = [labels[index].mean() for index in parts]
    assert max(proportions) - min(proportions) < 0.02


def test_dataset_based_partition_preserves_environment_clients():
    labels = np.tile([0, 1], 40)
    sources = np.array(["ciciot"] * 40 + ["edge"] * 40)
    parts = partition_indices(
        labels, 4, "dataset_based", seed=4, source_datasets=sources
    )
    assert all(len(set(sources[index])) == 1 for index in parts)
    assert {sources[index[0]] for index in parts} == {"ciciot", "edge"}


def test_metrics_match_known_confusion_matrix():
    truth = np.array([0, 0, 0, 1, 1, 1])
    pred = np.array([0, 0, 1, 0, 1, 1])
    probability = np.array([0.1, 0.2, 0.7, 0.4, 0.8, 0.9])
    result = binary_metrics(truth, pred, probability)
    assert result["tn"] == 2 and result["fp"] == 1
    assert result["fn"] == 1 and result["tp"] == 2
    assert np.isclose(result["accuracy"], 4 / 6)
    assert np.isclose(result["precision"], 2 / 3)
    assert np.isclose(result["attack_recall"], 2 / 3)
    assert np.isclose(result["fpr"], 1 / 3)
    assert np.isclose(result["fnr"], 1 / 3)
    assert np.isclose(result["specificity"], 2 / 3)
    assert np.isclose(result["mcc"], 1 / 3)


def test_auc_is_null_when_only_one_true_class():
    result = binary_metrics(np.zeros(4), np.zeros(4), np.zeros(4))
    assert result["roc_auc"] is None
    assert result["pr_auc"] is None
    assert result["fpr"] == 0.0
    assert result["fnr"] is None
