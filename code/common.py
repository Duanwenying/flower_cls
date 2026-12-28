"""公共配置与工具函数。"""

import random
from pathlib import Path

import numpy as np
import torch
import torch.nn as nn
from torchvision import models


PROJECT_ROOT = Path(__file__).resolve().parent.parent
DATA_DIR = PROJECT_ROOT / "data"
RESULTS_DIR = PROJECT_ROOT / "results"
SAVE_MODEL_DIR = PROJECT_ROOT / "save_model"

SPLIT_SEED = 42
IMAGENET_MEAN = [0.485, 0.456, 0.406]
IMAGENET_STD = [0.229, 0.224, 0.225]

# exp0：随机初始化基线；exp1~exp4：两种训练模式 × 两个随机种子
EXPERIMENT_CONFIGS = {
    "exp0": {"mode": "full", "seed": 42, "pretrained": False},
    "exp1": {"mode": "freeze", "seed": 42},
    "exp2": {"mode": "layer4", "seed": 42},
    "exp3": {"mode": "freeze", "seed": 2025},
    "exp4": {"mode": "layer4", "seed": 2025},
}


def set_seed(seed):
    """固定随机种子。"""
    random.seed(seed)
    np.random.seed(seed)
    torch.manual_seed(seed)
    if torch.cuda.is_available():
        torch.cuda.manual_seed_all(seed)


def get_device():
    """自动选择 CUDA 或 CPU。"""
    return torch.device("cuda" if torch.cuda.is_available() else "cpu")


def build_resnet18(num_classes=102, pretrained=False):
    """构建 ResNet18 模型。"""
    weights = models.ResNet18_Weights.DEFAULT if pretrained else None
    model = models.resnet18(weights=weights)
    model.fc = nn.Linear(model.fc.in_features, num_classes)
    return model


def resolve_weights_path(exp, weights=None):
    """获取指定实验的权重路径。"""
    if weights:
        return Path(weights)
    return SAVE_MODEL_DIR / exp / "best.pth"


def load_resnet18(weights_path, device, num_classes=102):
    """加载 ResNet18 权重并返回模型和 checkpoint。"""
    model = build_resnet18(num_classes=num_classes, pretrained=False)
    checkpoint = torch.load(
        weights_path,
        map_location=device,
        weights_only=True,
    )

    if isinstance(checkpoint, dict) and "model_state_dict" in checkpoint:
        state_dict = checkpoint["model_state_dict"]
    else:
        state_dict = checkpoint

    model.load_state_dict(state_dict)
    model = model.to(device)
    model.eval()
    return model, checkpoint
