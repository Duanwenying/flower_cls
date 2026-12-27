"""测试评估的公共函数。"""

import csv
from pathlib import Path

import matplotlib

matplotlib.use("Agg")

import matplotlib.pyplot as plt
import seaborn as sns


OUTPUT_DPI = 300
PROJECT_ROOT = Path(__file__).resolve().parent.parent


def normalize_image_path(image_path, project_root=PROJECT_ROOT):
    """将项目内图片路径转换为可移植的相对路径。"""
    path = Path(image_path)
    if not path.is_absolute():
        return path.as_posix()

    try:
        return path.resolve().relative_to(project_root.resolve()).as_posix()
    except ValueError:
        return path.as_posix()


def calculate_top3_accuracy(labels, top3_indices):
    """计算真实标签落在 Top3 预测中的比例。"""
    correct = sum(
        int(true_label) in top3
        for true_label, top3 in zip(labels, top3_indices)
    )
    return correct / len(labels) * 100


def save_per_class_metrics(
    class_names,
    precision,
    recall,
    f1,
    support,
    output_path,
):
    """保存每一类的 precision、recall、F1 和 support。"""
    with open(output_path, "w", newline="", encoding="utf-8") as file:
        writer = csv.writer(file)
        writer.writerow(
            [
                "class_index",
                "class_name",
                "precision",
                "recall",
                "f1_score",
                "support",
            ]
        )
        for index, name in enumerate(class_names):
            writer.writerow(
                [
                    index,
                    name,
                    f"{precision[index]:.6f}",
                    f"{recall[index]:.6f}",
                    f"{f1[index]:.6f}",
                    int(support[index]),
                ]
            )


def save_error_samples(error_rows, output_path):
    """保存错误样本明细，并统一使用项目相对路径。"""
    fieldnames = [
        "image_path",
        "true_label",
        "true_name",
        "predicted_label",
        "predicted_name",
        "confidence",
    ]
    normalized_rows = []
    for row in error_rows:
        normalized_row = dict(row)
        normalized_row["image_path"] = normalize_image_path(
            row.get("image_path", "")
        )
        normalized_rows.append(normalized_row)

    with open(output_path, "w", newline="", encoding="utf-8") as file:
        writer = csv.DictWriter(file, fieldnames=fieldnames)
        writer.writeheader()
        writer.writerows(normalized_rows)


def save_metrics_summary(
    model_name,
    accuracy_percent,
    macro_precision,
    macro_recall,
    macro_f1,
    top3_accuracy,
    errors,
    output_path,
    test_loss=None,
):
    """保存单个模型的五项统一指标。"""
    with open(output_path, "w", newline="", encoding="utf-8-sig") as file:
        writer = csv.writer(file)
        writer.writerow(
            [
                "model",
                "accuracy",
                "macro_precision",
                "macro_recall",
                "macro_f1",
                "top3_accuracy",
                "errors",
                "test_loss",
            ]
        )
        writer.writerow(
            [
                model_name,
                f"{accuracy_percent:.6f}",
                f"{macro_precision:.6f}",
                f"{macro_recall:.6f}",
                f"{macro_f1:.6f}",
                f"{top3_accuracy:.6f}",
                errors,
                "" if test_loss is None else f"{test_loss:.6f}",
            ]
        )


def save_confusion_matrix(
    matrix,
    class_names,
    title,
    output_path,
    x_label="Predicted Class",
    y_label="True Class",
):
    """绘制并保存混淆矩阵。"""
    fig, ax = plt.subplots(figsize=(22, 20))
    sns.heatmap(
        matrix,
        annot=False,
        cmap="Blues",
        xticklabels=class_names,
        yticklabels=class_names,
        cbar_kws={"label": "Sample Count"},
        ax=ax,
    )
    ax.set_title(title)
    ax.set_xlabel(x_label)
    ax.set_ylabel(y_label)
    ax.set_xticklabels(class_names, rotation=90, fontsize=6)
    ax.set_yticklabels(class_names, rotation=0, fontsize=6)
    fig.tight_layout()
    fig.savefig(output_path, dpi=OUTPUT_DPI, bbox_inches="tight")
    plt.close(fig)
