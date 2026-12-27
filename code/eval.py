"""Flowers102 测试集评估脚本。"""

import argparse

import numpy as np
import torch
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
        calculate_top3_accuracy,
        save_confusion_matrix,
        save_error_samples,
        save_metrics_summary,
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
        calculate_top3_accuracy,
        save_confusion_matrix,
        save_error_samples,
        save_metrics_summary,
        save_per_class_metrics,
    )


def parse_args():
    parser = argparse.ArgumentParser(description="Flowers102 测试集评估")
    parser.add_argument(
        "--exp",
        choices=["exp0", "exp1", "exp2", "exp3", "exp4"],
        default="exp1",
        help="实验组名称",
    )
    parser.add_argument(
        "--weights",
        default=None,
        help="权重路径，默认使用 save_model/<exp>/best.pth",
    )
    parser.add_argument("--data-dir", default=str(DATA_DIR), help="数据目录")
    parser.add_argument("--batch-size", type=int, default=32, help="批次大小")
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
    parser.add_argument(
        "--quiet",
        action="store_true",
        help="不打印每一类指标",
    )
    return parser.parse_args()


@torch.no_grad()
def run_inference(model, dataloader, device):
    """测试集推理，返回标签、预测、Top3、错误样本和测试 loss。"""
    model.eval()
    all_labels = []
    all_predictions = []
    all_top3 = []
    error_rows = []
    running_loss = 0.0
    total_samples = 0

    dataset = dataloader.dataset
    offset = 0

    for images, labels in tqdm(dataloader, desc="测试推理", leave=False):
        images = images.to(device)
        labels = labels.to(device)

        outputs = model(images)
        loss = torch.nn.functional.cross_entropy(outputs, labels)
        probabilities = torch.softmax(outputs, dim=1)
        confidences, predictions = probabilities.max(dim=1)
        _, top3_indices = torch.topk(
            probabilities,
            k=3,
            dim=1,
            largest=True,
            sorted=True,
        )

        batch_labels = labels.cpu().numpy()
        batch_predictions = predictions.cpu().numpy()
        batch_confidences = confidences.cpu().numpy()
        batch_top3 = top3_indices.cpu().numpy().tolist()

        all_labels.extend(batch_labels.tolist())
        all_predictions.extend(batch_predictions.tolist())
        all_top3.extend(batch_top3)
        running_loss += loss.item() * len(batch_labels)
        total_samples += len(batch_labels)

        for index in range(len(batch_labels)):
            true_label = int(batch_labels[index])
            predicted_label = int(batch_predictions[index])
            if true_label != predicted_label:
                image_path = dataset.samples[offset + index][0]
                error_rows.append(
                    {
                        "image_path": str(image_path),
                        "true_label": true_label,
                        "true_name": dataset.class_names[true_label],
                        "predicted_label": predicted_label,
                        "predicted_name": dataset.class_names[predicted_label],
                        "confidence": f"{batch_confidences[index]:.6f}",
                    }
                )

        offset += len(batch_labels)

    return (
        all_labels,
        all_predictions,
        all_top3,
        error_rows,
        running_loss / total_samples,
    )


def main():
    args = parse_args()
    device = get_device()
    print(f"使用设备: {device}")

    weights_path = resolve_weights_path(args.exp, args.weights)
    if not weights_path.is_file():
        raise FileNotFoundError(f"找不到模型权重: {weights_path}")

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

    class_names = test_dataset.class_names
    num_classes = len(class_names)
    model, _ = load_resnet18(
        weights_path,
        device=device,
        num_classes=num_classes,
    )

    (
        true_labels,
        predictions,
        top3_indices,
        error_rows,
        test_loss,
    ) = run_inference(model, test_loader, device)

    overall_accuracy = accuracy_score(true_labels, predictions)
    precision, recall, f1, support = precision_recall_fscore_support(
        true_labels,
        predictions,
        labels=np.arange(num_classes),
        zero_division=0,
    )
    matrix = confusion_matrix(
        true_labels,
        predictions,
        labels=np.arange(num_classes),
    )
    accuracy_percent = overall_accuracy * 100
    macro_precision = float(np.mean(precision)) * 100
    macro_recall = float(np.mean(recall)) * 100
    macro_f1 = float(np.mean(f1)) * 100
    top3_accuracy = calculate_top3_accuracy(true_labels, top3_indices)

    result_dir = RESULTS_DIR / args.exp
    result_dir.mkdir(parents=True, exist_ok=True)

    metrics_path = result_dir / "classes.csv"
    error_path = result_dir / "errors.csv"
    matrix_path = result_dir / "matrix.png"
    summary_path = result_dir / "metrics.csv"

    save_per_class_metrics(
        class_names,
        precision,
        recall,
        f1,
        support,
        metrics_path,
    )
    save_error_samples(error_rows, error_path)
    save_confusion_matrix(
        matrix,
        class_names,
        f"Flowers102 Confusion Matrix (Accuracy: {accuracy_percent:.2f}%)",
        matrix_path,
    )
    save_metrics_summary(
        args.exp,
        accuracy_percent,
        macro_precision,
        macro_recall,
        macro_f1,
        top3_accuracy,
        len(error_rows),
        summary_path,
        test_loss=test_loss,
    )

    print(f"测试集准确率: {accuracy_percent:.2f}%")
    print(f"Macro Precision: {macro_precision:.2f}%")
    print(f"Macro Recall: {macro_recall:.2f}%")
    print(f"Macro-F1: {macro_f1:.2f}%")
    print(f"Top3 准确率: {top3_accuracy:.2f}%")
    print(f"测试集 Loss: {test_loss:.4f}")

    if not args.quiet:
        print("每一类精确率与召回率:")
        for index, name in enumerate(class_names):
            print(
                f"[{index:03d}] {name}: "
                f"precision={precision[index]:.4f}, "
                f"recall={recall[index]:.4f}"
            )

    print(f"错误样本数量: {len(error_rows)}")
    print(f"逐类别指标: {metrics_path}")
    print(f"指标汇总: {summary_path}")
    print(f"错误样本: {error_path}")
    print(f"混淆矩阵: {matrix_path}")


if __name__ == "__main__":
    main()
