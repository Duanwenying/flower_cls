"""Flowers102 数据加载、过滤、划分与增强。"""

from collections import Counter
from pathlib import Path

import numpy as np
import torch
from PIL import Image
from scipy.io import loadmat
from sklearn.model_selection import train_test_split
from torch.utils.data import DataLoader, Dataset
from torchvision import transforms
from torchvision.datasets import Flowers102

try:
    from .common import DATA_DIR, IMAGENET_MEAN, IMAGENET_STD, SPLIT_SEED
except ImportError:
    from common import DATA_DIR, IMAGENET_MEAN, IMAGENET_STD, SPLIT_SEED


# 与网页类别映射保持一致，统一去掉原始类别名末尾的问号
CLASS_NAMES = [str(name).rstrip("?") for name in Flowers102.classes]


class Flowers102Dataset(Dataset):
    """Flowers102 自定义数据集。"""

    def __init__(self, samples, class_names, transform=None, split="train"):
        self.samples = samples
        self.class_names = class_names
        self.transform = transform
        self.split = split

    def __len__(self):
        return len(self.samples)

    def __getitem__(self, index):
        image_path, label = self.samples[index]
        image = Image.open(image_path).convert("RGB")
        if self.transform is not None:
            image = self.transform(image)
        return image, label


def load_flower_samples(data_dir=DATA_DIR):
    """读取图片和标签，并过滤灰度图及小于 32 像素的图片。"""
    base_dir = Path(data_dir) / "flowers-102"
    image_dir = base_dir / "jpg"
    label_path = base_dir / "imagelabels.mat"

    if not image_dir.is_dir() or not any(image_dir.glob("*.jpg")):
        raise FileNotFoundError(
            f"未找到 Flowers102 图片，请先解压 {base_dir / '102flowers.tgz'}"
        )
    if not label_path.is_file():
        raise FileNotFoundError(f"未找到标签文件: {label_path}")

    labels_data = loadmat(str(label_path))["labels"].squeeze()
    samples = []
    filter_stats = Counter()

    for image_id in range(1, len(labels_data) + 1):
        image_path = image_dir / f"image_{image_id:05d}.jpg"
        if not image_path.is_file():
            filter_stats["missing"] += 1
            continue

        try:
            with Image.open(image_path) as image:
                width, height = image.size
                mode = image.mode
        except Exception:
            filter_stats["unreadable"] += 1
            continue

        # 过滤灰度图
        if mode in ("L", "1", "I", "F"):
            filter_stats["grayscale"] += 1
            continue

        # 过滤小于 32 像素的图片
        if width < 32 or height < 32:
            filter_stats["small"] += 1
            continue

        label = int(np.asarray(labels_data[image_id - 1]).item()) - 1
        if 0 <= label < len(CLASS_NAMES):
            samples.append((image_path, label))
        else:
            filter_stats["invalid_label"] += 1

    filter_stats["kept"] = len(samples)
    return samples, dict(filter_stats)


def split_samples(
    samples,
    seed=SPLIT_SEED,
    train_ratio=0.7,
    val_ratio=0.15,
    test_ratio=0.15,
):
    """按固定随机种子分层划分 train、val、test。"""
    if abs(train_ratio + val_ratio + test_ratio - 1.0) > 1e-6:
        raise ValueError("train_ratio、val_ratio、test_ratio 之和必须为 1")

    indices = np.arange(len(samples))
    labels = [label for _, label in samples]

    train_indices, temp_indices = train_test_split(
        indices,
        test_size=val_ratio + test_ratio,
        random_state=seed,
        stratify=labels,
    )
    temp_labels = [labels[index] for index in temp_indices]
    val_indices, test_indices = train_test_split(
        temp_indices,
        test_size=test_ratio / (val_ratio + test_ratio),
        random_state=seed,
        stratify=temp_labels,
    )

    train_samples = [samples[index] for index in train_indices]
    val_samples = [samples[index] for index in val_indices]
    test_samples = [samples[index] for index in test_indices]
    return train_samples, val_samples, test_samples


def build_transform(split):
    """构建训练强增强与验证/测试弱增强。"""
    if split == "train":
        return transforms.Compose(
            [
                transforms.RandomResizedCrop(224, scale=(0.6, 1.0)),
                transforms.RandomHorizontalFlip(),
                transforms.RandomRotation(15),
                transforms.ColorJitter(
                    brightness=0.3,
                    contrast=0.3,
                    saturation=0.3,
                    hue=0.1,
                ),
                transforms.ToTensor(),
                transforms.Normalize(IMAGENET_MEAN, IMAGENET_STD),
            ]
        )

    return transforms.Compose(
        [
            transforms.Resize(256),
            transforms.CenterCrop(224),
            transforms.ToTensor(),
            transforms.Normalize(IMAGENET_MEAN, IMAGENET_STD),
        ]
    )


def print_class_counts(train_dataset, val_dataset, test_dataset, class_names):
    """打印每一类在 train、val、test 中的样本数量。"""
    train_counts = Counter(label for _, label in train_dataset.samples)
    val_counts = Counter(label for _, label in val_dataset.samples)
    test_counts = Counter(label for _, label in test_dataset.samples)

    print("每类样本数量（train / val / test）：")
    for index, name in enumerate(class_names):
        print(
            f"[{index:03d}] {name}: "
            f"{train_counts[index]} / {val_counts[index]} / {test_counts[index]}"
        )

    print(
        f"总计: {len(train_dataset)} / "
        f"{len(val_dataset)} / {len(test_dataset)}"
    )


def build_datasets(
    data_dir=DATA_DIR,
    split_seed=SPLIT_SEED,
    verbose=True,
):
    """构建 train、val、test 数据集。"""
    samples, filter_stats = load_flower_samples(data_dir)
    train_samples, val_samples, test_samples = split_samples(
        samples,
        seed=split_seed,
    )

    train_dataset = Flowers102Dataset(
        train_samples,
        CLASS_NAMES,
        transform=build_transform("train"),
        split="train",
    )
    val_dataset = Flowers102Dataset(
        val_samples,
        CLASS_NAMES,
        transform=build_transform("val"),
        split="val",
    )
    test_dataset = Flowers102Dataset(
        test_samples,
        CLASS_NAMES,
        transform=build_transform("test"),
        split="test",
    )

    if verbose:
        print(
            "图片过滤统计: "
            f"灰度图={filter_stats.get('grayscale', 0)}, "
            f"小于32像素={filter_stats.get('small', 0)}, "
            f"读取失败={filter_stats.get('unreadable', 0)}, "
            f"缺失={filter_stats.get('missing', 0)}, "
            f"保留={filter_stats.get('kept', 0)}"
        )
        print_class_counts(
            train_dataset,
            val_dataset,
            test_dataset,
            CLASS_NAMES,
        )

    return train_dataset, val_dataset, test_dataset, filter_stats


def get_dataloader(
    dataset,
    batch_size=32,
    shuffle=False,
    num_workers=0,
):
    """DataLoader 工厂函数。"""
    return DataLoader(
        dataset,
        batch_size=batch_size,
        shuffle=shuffle,
        num_workers=num_workers,
        pin_memory=torch.cuda.is_available(),
    )


def get_dataloaders(
    data_dir=DATA_DIR,
    batch_size=32,
    num_workers=0,
    split_seed=SPLIT_SEED,
    verbose=True,
):
    """返回 train、val、test 三个 DataLoader。"""
    train_dataset, val_dataset, test_dataset, _ = build_datasets(
        data_dir=data_dir,
        split_seed=split_seed,
        verbose=verbose,
    )

    generator = torch.Generator()
    generator.manual_seed(split_seed)

    train_loader = DataLoader(
        train_dataset,
        batch_size=batch_size,
        shuffle=True,
        num_workers=num_workers,
        pin_memory=torch.cuda.is_available(),
        generator=generator,
    )
    val_loader = get_dataloader(
        val_dataset,
        batch_size=batch_size,
        shuffle=False,
        num_workers=num_workers,
    )
    test_loader = get_dataloader(
        test_dataset,
        batch_size=batch_size,
        shuffle=False,
        num_workers=num_workers,
    )
    return train_loader, val_loader, test_loader


if __name__ == "__main__":
    train_dataset, val_dataset, test_dataset, _ = build_datasets()
    train_loader = get_dataloader(train_dataset, batch_size=32, shuffle=True)
    images, labels = next(iter(train_loader))
    print(f"测试批次: images={tuple(images.shape)}, labels={tuple(labels.shape)}")
