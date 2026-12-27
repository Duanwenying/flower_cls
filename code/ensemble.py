"""评估 exp2、exp4 单模型及 exp2+exp4 概率集成效果。"""

import argparse
import csv

import matplotlib

matplotlib.use("Agg")

import matplotlib.pyplot as plt
import numpy as np
import torch
import torch.nn.functional as F
from sklearn.metrics import (
    accuracy_score,
    confusion_matrix,
    precision_recall_fscore_support,
)
from tqdm import tqdm

try:
    from .common import (
        DATA_DIR,
        RESULTS_DIR,
        SPLIT_SEED,
        get_device,
        load_resnet18,
        resolve_weights_path,
    )
    from .dataset import build_datasets, get_dataloader
    from .metrics import (
        save_confusion_matrix,
        save_error_samples,
        save_per_class_metrics,
    )
except ImportError:
    from common import (
        DATA_DIR,
        RESULTS_DIR,
        SPLIT_SEED,
        get_device,
        load_resnet18,
        resolve_weights_path,
    )
    from dataset import build_datasets, get_dataloader
    from metrics import (
        save_confusion_matrix,
        save_error_samples,
        save_per_class_metrics,
    )


OUTPUT_DPI = 300


def parse_args():
    parser = argparse.ArgumentParser(
        description="评估 exp2、exp4 与概率集成模型"
    )
    parser.add_argument("--data-dir", default=str(DATA_DIR), help="数据目录")
    parser.add_argument("--batch-size", type=int, default=64, help="批次大小")
    parser.add_argument("--num-workers", type=int, default=4, help="数据线程数")
    parser.add_argument(
        "--split-seed",
        type=int,
        default=SPLIT_SEED,
        help="train/val/test 划分随机种子",
    )
    parser.add_argument(
        "--no-data-stats",
        action="store_true",
        help="不打印每类样本数量",
    )
    return parser.parse_args()


def set_chinese_font():
    plt.rcParams["font.sans-serif"] = [
        "Microsoft YaHei",
        "SimHei",
        "Arial Unicode MS",
        "DejaVu Sans",
    ]
    plt.rcParams["axes.unicode_minus"] = False


def calculate_metrics(labels, predictions, top3_indices):
    """计算准确率、Macro 指标和 Top3 准确率。"""
    accuracy = accuracy_score(labels, predictions) * 100
    precision, recall, f1, _ = precision_recall_fscore_support(
        labels,
        predictions,
        average="macro",
        zero_division=0,
    )
    top3_correct = sum(
        int(true_label) in top3
        for true_label, top3 in zip(labels, top3_indices)
    )
    top3_accuracy = top3_correct / len(labels) * 100
    errors = int(np.sum(np.asarray(labels) != np.asarray(predictions)))
    return {
        "accuracy": accuracy,
        "macro_precision": precision * 100,
        "macro_recall": recall * 100,
        "macro_f1": f1 * 100,
        "top3_accuracy": top3_accuracy,
        "errors": errors,
    }


@torch.inference_mode()
def run_inference(models, dataloader, device):
    """同时运行 exp2、exp4 并计算平均概率集成结果。"""
    model_exp2, model_exp4 = models
    dataset = dataloader.dataset

    labels_all = []
    variant_data = {
        "exp2": {
            "predictions": [],
            "top3": [],
            "confidences": [],
            "loss_sum": 0.0,
            "count": 0,
        },
        "exp4": {
            "predictions": [],
            "top3": [],
            "confidences": [],
            "loss_sum": 0.0,
            "count": 0,
        },
        "ensemble": {
            "predictions": [],
            "top3": [],
            "confidences": [],
            "loss_sum": 0.0,
            "count": 0,
        },
    }
    ensemble_error_rows = []
    offset = 0

    for images, labels in tqdm(dataloader, desc="集成评估", leave=False):
        images = images.to(device)
        labels_device = labels.to(device)
        labels_cpu = labels.cpu().numpy()
        labels_all.extend(labels_cpu.tolist())

        logits_exp2 = model_exp2(images)
        logits_exp4 = model_exp4(images)
        probs_exp2 = F.softmax(logits_exp2, dim=1)
        probs_exp4 = F.softmax(logits_exp4, dim=1)
        probs_ensemble = (probs_exp2 + probs_exp4) / 2

        losses = {
            "exp2": F.cross_entropy(logits_exp2, labels_device),
            "exp4": F.cross_entropy(logits_exp4, labels_device),
            "ensemble": F.nll_loss(
                torch.log(probs_ensemble.clamp_min(1e-12)),
                labels_device,
            ),
        }
        batch_variants = {
            "exp2": probs_exp2,
            "exp4": probs_exp4,
            "ensemble": probs_ensemble,
        }

        for name, probabilities in batch_variants.items():
            confidences, predictions = probabilities.max(dim=1)
            _, top3_indices = torch.topk(
                probabilities,
                k=3,
                dim=1,
                largest=True,
                sorted=True,
            )
            variant_data[name]["predictions"].extend(
                predictions.cpu().numpy().tolist()
            )
            variant_data[name]["top3"].extend(
                top3_indices.cpu().numpy().tolist()
            )
            variant_data[name]["confidences"].extend(
                confidences.cpu().numpy().tolist()
            )
            variant_data[name]["loss_sum"] += losses[name].item() * len(labels)
            variant_data[name]["count"] += len(labels)

        ensemble_predictions = variant_data["ensemble"]["predictions"][-len(labels):]
        ensemble_confidences = variant_data["ensemble"]["confidences"][-len(labels):]
        for index in range(len(labels)):
            true_label = int(labels_cpu[index])
            predicted_label = int(ensemble_predictions[index])
            if true_label == predicted_label:
                continue

            image_path = dataset.samples[offset + index][0]
            ensemble_error_rows.append(
                {
                    "image_path": str(image_path),
                    "true_label": true_label,
                    "true_name": dataset.class_names[true_label],
                    "predicted_label": predicted_label,
                    "predicted_name": dataset.class_names[predicted_label],
                    "confidence": f"{ensemble_confidences[index]:.6f}",
                }
            )

        offset += len(labels)

    test_losses = {
        name: data["loss_sum"] / data["count"]
        for name, data in variant_data.items()
    }
    return labels_all, variant_data, ensemble_error_rows, test_losses


def save_ensemble_details(
    labels,
    predictions,
    class_names,
    error_rows,
    output_dir,
):
    """保存集成模型的逐类指标、错误样本和混淆矩阵。"""
    num_classes = len(class_names)
    precision, recall, f1, support = precision_recall_fscore_support(
        labels,
        predictions,
        labels=np.arange(num_classes),
        zero_division=0,
    )

    metrics_path = output_dir / "classes.csv"
    save_per_class_metrics(
        class_names,
        precision,
        recall,
        f1,
        support,
        metrics_path,
    )

    error_path = output_dir / "errors.csv"
    save_error_samples(error_rows, error_path)

    matrix = confusion_matrix(
        labels,
        predictions,
        labels=np.arange(num_classes),
    )
    matrix_path = output_dir / "matrix.png"
    save_confusion_matrix(
        matrix,
        class_names,
        "exp2 + exp4 概率集成混淆矩阵",
        matrix_path,
        x_label="预测类别",
        y_label="真实类别",
    )

    return metrics_path, error_path, matrix_path


def save_summary(summary_rows, output_dir):
    """保存三组评估汇总 CSV 并绘制指标对比图。"""
    summary_path = output_dir / "summary.csv"
    with open(summary_path, "w", newline="", encoding="utf-8-sig") as file:
        writer = csv.DictWriter(file, fieldnames=list(summary_rows[0].keys()))
        writer.writeheader()
        writer.writerows(summary_rows)

    names = [row["model"] for row in summary_rows]
    x = np.arange(len(names))
    width = 0.25

    fig, ax = plt.subplots(figsize=(9, 5.5))
    bars1 = ax.bar(
        x - width,
        [row["accuracy"] for row in summary_rows],
        width,
        label="准确率",
        color="#4F8A5B",
    )
    bars2 = ax.bar(
        x,
        [row["macro_f1"] for row in summary_rows],
        width,
        label="Macro-F1",
        color="#7FB3D5",
    )
    bars3 = ax.bar(
        x + width,
        [row["top3_accuracy"] for row in summary_rows],
        width,
        label="Top3 准确率",
        color="#A8D5A2",
    )

    for bars in (bars1, bars2, bars3):
        for bar in bars:
            height = bar.get_height()
            ax.annotate(
                f"{height:.2f}",
                xy=(bar.get_x() + bar.get_width() / 2, height),
                xytext=(0, 3),
                textcoords="offset points",
                ha="center",
                va="bottom",
                fontsize=8,
            )

    ax.set_title("exp2 + exp4 概率集成效果对比", fontsize=14, pad=34)
    ax.set_xlabel("模型", fontsize=12)
    ax.set_ylabel("百分比 (%)", fontsize=12)
    ax.set_xticks(x)
    ax.set_xticklabels(names)
    ax.set_ylim(0, 105)
    ax.legend(
        loc="lower center",
        bbox_to_anchor=(0.5, 1.01),
        ncol=3,
        frameon=False,
        fontsize=9,
    )
    ax.grid(True, axis="y", linestyle="--", alpha=0.35)
    ax.set_axisbelow(True)

    comparison_path = output_dir / "compare.png"
    fig.tight_layout()
    fig.savefig(comparison_path, dpi=OUTPUT_DPI, bbox_inches="tight")
    plt.close(fig)
    return summary_path, comparison_path


def main():
    args = parse_args()
    set_chinese_font()
    device = get_device()
    print(f"使用设备: {device}")

    _, _, test_dataset, _ = build_datasets(
        data_dir=args.data_dir,
        split_seed=args.split_seed,
        verbose=not args.no_data_stats,
    )
    test_loader = get_dataloader(
        test_dataset,
        batch_size=args.batch_size,
        shuffle=False,
        num_workers=args.num_workers,
    )

    model_exp2, _ = load_resnet18(
        resolve_weights_path("exp2"),
        device=device,
        num_classes=len(test_dataset.class_names),
    )
    model_exp4, _ = load_resnet18(
        resolve_weights_path("exp4"),
        device=device,
        num_classes=len(test_dataset.class_names),
    )

    labels, variant_data, error_rows, test_losses = run_inference(
        (model_exp2, model_exp4),
        test_loader,
        device,
    )

    summary_rows = []
    for name in ["exp2", "exp4", "ensemble"]:
        data = variant_data[name]
        metrics = calculate_metrics(
            labels,
            data["predictions"],
            data["top3"],
        )
        summary_rows.append(
            {
                "model": name,
                **metrics,
                "test_loss": round(test_losses[name], 6),
            }
        )

    output_dir = RESULTS_DIR / "ensemble"
    output_dir.mkdir(parents=True, exist_ok=True)

    metrics_path, error_path, matrix_path = save_ensemble_details(
        labels,
        variant_data["ensemble"]["predictions"],
        test_dataset.class_names,
        error_rows,
        output_dir,
    )
    summary_path, comparison_path = save_summary(summary_rows, output_dir)

    print("模型对比结果：")
    for row in summary_rows:
        print(
            f"{row['model']}: "
            f"准确率={row['accuracy']:.2f}% | "
            f"Macro-F1={row['macro_f1']:.2f}% | "
            f"Top3准确率={row['top3_accuracy']:.2f}% | "
            f"错误数={row['errors']} | "
            f"test_loss={row['test_loss']:.4f}"
        )
    print(f"集成指标明细: {metrics_path}")
    print(f"集成错误样本: {error_path}")
    print(f"集成混淆矩阵: {matrix_path}")
    print(f"集成汇总表: {summary_path}")
    print(f"集成对比图: {comparison_path}")


if __name__ == "__main__":
    main()
