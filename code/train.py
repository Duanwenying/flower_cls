"""Flowers102 ResNet18 训练脚本。"""

import argparse
import csv
import time

import torch
import torch.nn as nn
from tqdm import tqdm

try:
    from .common import (
        DATA_DIR,
        EXPERIMENT_CONFIGS,
        RESULTS_DIR,
        SAVE_MODEL_DIR,
        SPLIT_SEED,
        build_resnet18,
        get_device,
        set_seed,
    )
    from .dataset import get_dataloaders
except ImportError:
    from common import (
        DATA_DIR,
        EXPERIMENT_CONFIGS,
        RESULTS_DIR,
        SAVE_MODEL_DIR,
        SPLIT_SEED,
        build_resnet18,
        get_device,
        set_seed,
    )
    from dataset import get_dataloaders


def parse_args():
    parser = argparse.ArgumentParser(description="Flowers102 ResNet18 训练")
    parser.add_argument(
        "--exp",
        choices=list(EXPERIMENT_CONFIGS.keys()),
        default="exp1",
        help="实验组名称",
    )
    parser.add_argument(
        "--mode",
        choices=["freeze", "layer4", "full"],
        default=None,
        help="freeze: 只训练分类头；layer4: 解冻 layer4 和分类头；full: 全参数训练",
    )
    parser.add_argument("--epochs", type=int, default=10, help="最大训练轮数")
    parser.add_argument("--patience", type=int, default=4, help="早停耐心值")
    parser.add_argument("--data-dir", default=str(DATA_DIR), help="数据目录")
    parser.add_argument("--batch-size", type=int, default=32, help="批次大小")
    parser.add_argument("--num-workers", type=int, default=4, help="数据线程数")
    parser.add_argument(
        "--learning-rate",
        type=float,
        default=1e-3,
        help="分类头学习率",
    )
    parser.add_argument(
        "--fine-tune-learning-rate",
        type=float,
        default=1e-4,
        help="layer4 微调学习率",
    )
    parser.add_argument(
        "--split-seed",
        type=int,
        default=SPLIT_SEED,
        help="train/val/test 划分随机种子",
    )
    parser.add_argument(
        "--seed",
        type=int,
        default=None,
        help="训练随机种子，默认取实验配置",
    )
    parser.add_argument(
        "--no-data-stats",
        action="store_true",
        help="不打印每类样本数量",
    )
    return parser.parse_args()


def train_one_epoch(model, dataloader, criterion, optimizer, device):
    """训练一个 epoch。"""
    model.train()
    running_loss = 0.0
    correct = 0
    total = 0

    progress = tqdm(dataloader, desc="训练", leave=False)
    for images, labels in progress:
        images = images.to(device)
        labels = labels.to(device)

        optimizer.zero_grad()
        outputs = model(images)
        loss = criterion(outputs, labels)
        loss.backward()
        optimizer.step()

        running_loss += loss.item() * labels.size(0)
        predictions = outputs.argmax(dim=1)
        correct += (predictions == labels).sum().item()
        total += labels.size(0)

        progress.set_postfix(
            loss=f"{running_loss / total:.4f}",
            acc=f"{correct / total:.4f}",
        )

    return running_loss / total, correct / total


@torch.no_grad()
def evaluate(model, dataloader, criterion, device):
    """在验证集上评估。"""
    model.eval()
    running_loss = 0.0
    correct = 0
    total = 0

    for images, labels in tqdm(dataloader, desc="验证", leave=False):
        images = images.to(device)
        labels = labels.to(device)

        outputs = model(images)
        loss = criterion(outputs, labels)

        running_loss += loss.item() * labels.size(0)
        predictions = outputs.argmax(dim=1)
        correct += (predictions == labels).sum().item()
        total += labels.size(0)

    return running_loss / total, correct / total


def configure_model(model, mode, learning_rate, fine_tune_learning_rate):
    """配置冻结模式和优化器。"""
    for parameter in model.parameters():
        parameter.requires_grad = False

    if mode == "full":
        for parameter in model.parameters():
            parameter.requires_grad = True
        backbone_params = [
            parameter
            for name, parameter in model.named_parameters()
            if not name.startswith("fc.")
        ]
        optimizer = torch.optim.Adam(
            [
                {
                    "params": backbone_params,
                    "lr": fine_tune_learning_rate,
                },
                {
                    "params": model.fc.parameters(),
                    "lr": learning_rate,
                },
            ]
        )
        return optimizer

    if mode == "freeze":
        for parameter in model.fc.parameters():
            parameter.requires_grad = True
        optimizer = torch.optim.Adam(
            model.fc.parameters(),
            lr=learning_rate,
        )
        return optimizer

    if mode == "layer4":
        for parameter in model.layer4.parameters():
            parameter.requires_grad = True
        for parameter in model.fc.parameters():
            parameter.requires_grad = True
        optimizer = torch.optim.Adam(
            [
                {
                    "params": model.layer4.parameters(),
                    "lr": fine_tune_learning_rate,
                },
                {
                    "params": model.fc.parameters(),
                    "lr": learning_rate,
                },
            ]
        )
        return optimizer

    raise ValueError(f"不支持的训练模式: {mode}")


def main():
    args = parse_args()
    config = EXPERIMENT_CONFIGS[args.exp]
    mode = args.mode or config["mode"]
    seed = config["seed"] if args.seed is None else args.seed
    pretrained = config.get("pretrained", True)

    if args.epochs <= 0:
        raise ValueError("epochs 必须大于 0")

    set_seed(seed)
    device = get_device()

    result_dir = RESULTS_DIR / args.exp
    model_dir = SAVE_MODEL_DIR / args.exp
    result_dir.mkdir(parents=True, exist_ok=True)
    model_dir.mkdir(parents=True, exist_ok=True)

    log_path = result_dir / "train.csv"
    best_model_path = model_dir / "best.pth"

    if args.exp == "exp0":
        print("【exp0：基线对照组，随机初始化，从头训练，无迁移学习】")

    print(f"实验: {args.exp} | 模式: {mode} | 随机种子: {seed}")
    print(f"使用设备: {device}")

    train_loader, val_loader, _ = get_dataloaders(
        data_dir=args.data_dir,
        batch_size=args.batch_size,
        num_workers=args.num_workers,
        split_seed=args.split_seed,
        verbose=not args.no_data_stats,
    )

    class_names = train_loader.dataset.class_names
    print(
        f"数据集样本数: 训练={len(train_loader.dataset)}, "
        f"验证={len(val_loader.dataset)}"
    )

    model = build_resnet18(
        num_classes=len(class_names),
        pretrained=pretrained,
    )
    optimizer = configure_model(
        model,
        mode,
        args.learning_rate,
        args.fine_tune_learning_rate,
    )
    model = model.to(device)

    criterion = nn.CrossEntropyLoss()
    best_val_acc = -1.0
    best_epoch = 0
    bad_epochs = 0

    with open(log_path, "w", newline="", encoding="utf-8") as log_file:
        writer = csv.writer(log_file)
        writer.writerow(
            [
                "epoch",
                "train_loss",
                "train_acc",
                "val_loss",
                "val_acc",
                "lr_head",
                "lr_layer4",
                "elapsed_sec",
            ]
        )

        for epoch in range(1, args.epochs + 1):
            start_time = time.perf_counter()

            train_loss, train_acc = train_one_epoch(
                model,
                train_loader,
                criterion,
                optimizer,
                device,
            )
            val_loss, val_acc = evaluate(
                model,
                val_loader,
                criterion,
                device,
            )

            elapsed = time.perf_counter() - start_time
            lr_layer4 = (
                args.fine_tune_learning_rate
                if mode in ("layer4", "full")
                else ""
            )
            writer.writerow(
                [
                    epoch,
                    f"{train_loss:.6f}",
                    f"{train_acc:.6f}",
                    f"{val_loss:.6f}",
                    f"{val_acc:.6f}",
                    args.learning_rate,
                    lr_layer4,
                    f"{elapsed:.2f}",
                ]
            )
            log_file.flush()

            print(
                f"Epoch {epoch:02d}/{args.epochs} | "
                f"train_loss={train_loss:.4f} | "
                f"train_acc={train_acc * 100:.2f}% | "
                f"val_loss={val_loss:.4f} | "
                f"val_acc={val_acc * 100:.2f}%"
            )

            if val_acc > best_val_acc:
                best_val_acc = val_acc
                best_epoch = epoch
                bad_epochs = 0
                torch.save(
                    {
                        "model_state_dict": model.state_dict(),
                        "class_names": class_names,
                        "experiment": args.exp,
                        "mode": mode,
                        "pretrained": pretrained,
                        "seed": seed,
                        "epoch": epoch,
                        "val_acc": val_acc,
                    },
                    best_model_path,
                )
                print(f"已保存最优权重: {best_model_path}")
            else:
                bad_epochs += 1

            if args.patience > 0 and bad_epochs >= args.patience:
                print(f"验证集连续 {args.patience} 轮未提升，触发早停。")
                break

    print(f"训练完成，最优 Epoch: {best_epoch}")
    print(f"最优验证准确率: {best_val_acc * 100:.2f}%")
    print(f"最优权重: {best_model_path}")
    print(f"训练日志: {log_path}")


if __name__ == "__main__":
    main()
