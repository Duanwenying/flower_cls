"""Flowers102 Grad-CAM：展示正确样本和主体聚焦的混淆错误样本。"""

import argparse

import cv2
import numpy as np
import torch
import torch.nn.functional as F
from PIL import Image

try:
    from .common import (
        DATA_DIR,
        EXPERIMENT_CONFIGS,
        IMAGENET_MEAN,
        IMAGENET_STD,
        RESULTS_DIR,
        SPLIT_SEED,
        get_device,
        load_resnet18,
        resolve_weights_path,
    )
    from .dataset import get_dataloaders
except ImportError:
    from common import (
        DATA_DIR,
        EXPERIMENT_CONFIGS,
        IMAGENET_MEAN,
        IMAGENET_STD,
        RESULTS_DIR,
        SPLIT_SEED,
        get_device,
        load_resnet18,
        resolve_weights_path,
    )
    from dataset import get_dataloaders


# 热力图中主要激活落在主体区域的比例至少达到该值
MIN_SUBJECT_RATIO = 0.65


def parse_args():
    parser = argparse.ArgumentParser(description="Flowers102 Grad-CAM")
    parser.add_argument(
        "--exp",
        choices=["ensemble"] + list(EXPERIMENT_CONFIGS.keys()),
        default="ensemble",
        help="解释对象，默认 exp2 + exp4 集成模型",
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
    return parser.parse_args()


def load_models(exp_name, device, num_classes):
    """加载集成模型或指定单模型。"""
    model_exps = ["exp2", "exp4"] if exp_name == "ensemble" else [exp_name]
    models = []
    weights_info = []

    for model_exp in model_exps:
        weights_path = resolve_weights_path(model_exp)
        if not weights_path.is_file():
            raise FileNotFoundError(f"找不到模型权重: {weights_path}")

        model, _ = load_resnet18(
            weights_path,
            device=device,
            num_classes=num_classes,
        )
        model.eval()
        models.append(model)
        weights_info.append((model_exp, weights_path))

    return models, weights_info


def background_activation_ratio(cam, border_ratio=0.25, active_ratio=0.2):
    """将四周 25% 区域近似为背景，计算主要激活落在背景的比例。"""
    height, width = cam.shape
    border_x = int(width * border_ratio)
    border_y = int(height * border_ratio)

    background_mask = np.ones((height, width), dtype=bool)
    background_mask[
        border_y : height - border_y,
        border_x : width - border_x,
    ] = False

    threshold = np.quantile(cam, 1.0 - active_ratio)
    active_mask = cam >= threshold
    total_energy = cam[active_mask].sum()
    background_energy = cam[active_mask & background_mask].sum()
    return float(background_energy / (total_energy + 1e-8))


def compute_gradcam(model, image_tensor, target_class, device):
    """使用 ResNet18 的 layer4 原生梯度计算单模型 Grad-CAM。"""
    activations = []
    gradients = []

    def forward_hook(module, inputs, output):
        activations.append(output.detach())
        output.register_hook(lambda grad: gradients.append(grad.detach()))

    handle = model.layer4.register_forward_hook(forward_hook)
    model.zero_grad(set_to_none=True)

    try:
        inputs = image_tensor.unsqueeze(0).to(device)
        logits = model(inputs)
        score = logits[0, target_class]
        score.backward()
    finally:
        handle.remove()

    feature = activations[0]
    gradient = gradients[0]

    weights = gradient.mean(dim=(2, 3), keepdim=True)
    cam = F.relu((weights * feature).sum(dim=1, keepdim=True))
    cam = F.interpolate(
        cam,
        size=image_tensor.shape[-2:],
        mode="bilinear",
        align_corners=False,
    )
    cam = cam.squeeze().detach().cpu()
    cam = (cam - cam.min()) / (cam.max() - cam.min() + 1e-8)
    return cam.numpy()


def compute_combined_cam(models, image_tensor, target_class, device):
    """单模型 CAM 或 exp2+exp4 双模型平均 CAM。"""
    cams = [
        compute_gradcam(model, image_tensor, target_class, device)
        for model in models
    ]
    return np.mean(cams, axis=0)


@torch.no_grad()
def predict_probabilities(models, images, device):
    """返回单模型或集成模型的平均类别概率。"""
    images = images.to(device)
    probabilities = None

    for model in models:
        logits = model(images)
        model_probabilities = F.softmax(logits, dim=1)
        if probabilities is None:
            probabilities = model_probabilities
        else:
            probabilities = probabilities + model_probabilities

    return probabilities / len(models)


def restore_image(image_tensor):
    """将 ImageNet 归一化张量还原为图片数组。"""
    mean = torch.tensor(IMAGENET_MEAN).view(3, 1, 1)
    std = torch.tensor(IMAGENET_STD).view(3, 1, 1)
    image = image_tensor.detach().cpu() * std + mean
    image = image.clamp(0.0, 1.0).permute(1, 2, 0).numpy()
    return np.uint8(image * 255)


def save_overlay(image_tensor, cam, output_path):
    """保存原图与 Grad-CAM 热力图的叠加图。"""
    image = restore_image(image_tensor)
    cam_uint8 = np.uint8(np.clip(cam, 0.0, 1.0) * 255)

    heatmap = cv2.applyColorMap(cam_uint8, cv2.COLORMAP_JET)
    heatmap = cv2.cvtColor(heatmap, cv2.COLOR_BGR2RGB)
    overlay = cv2.addWeighted(image, 0.55, heatmap, 0.45, 0)

    Image.fromarray(overlay).save(output_path)


def find_samples(models, test_loader, device):
    """找到首个正确样本，以及其后热力聚焦主体的误分类样本。"""
    for model in models:
        model.eval()

    dataset = test_loader.dataset
    correct_sample = None
    wrong_sample = None
    wrong_cam = None
    wrong_background_ratio = None
    offset = 0

    for images, labels in test_loader:
        probabilities = predict_probabilities(models, images, device)
        confidences, predictions = probabilities.max(dim=1)

        for index in range(len(labels)):
            true_label = int(labels[index].item())
            predicted_label = int(predictions[index].item())
            sample = {
                "index": offset + index,
                "image_path": dataset.samples[offset + index][0],
                "image_tensor": images[index].detach().clone(),
                "true_label": true_label,
                "predicted_label": predicted_label,
                "confidence": float(confidences[index].item()),
            }

            if correct_sample is None:
                if true_label == predicted_label:
                    correct_sample = sample
                continue

            if true_label == predicted_label:
                continue

            cam = compute_combined_cam(
                models,
                sample["image_tensor"],
                predicted_label,
                device,
            )
            background_ratio = background_activation_ratio(cam)
            subject_ratio = 1.0 - background_ratio

            if subject_ratio >= MIN_SUBJECT_RATIO:
                wrong_sample = sample
                wrong_cam = cam
                wrong_background_ratio = background_ratio
                break

        offset += len(labels)
        if wrong_sample is not None:
            break

    if correct_sample is None:
        raise RuntimeError("测试集中没有找到预测正确的样本")
    if wrong_sample is None:
        raise RuntimeError("没有找到热力聚焦主体的误分类样本")

    return (
        correct_sample,
        wrong_sample,
        wrong_cam,
        wrong_background_ratio,
    )


def main():
    args = parse_args()
    device = get_device()
    print(f"使用设备: {device}")

    _, _, test_loader = get_dataloaders(
        data_dir=args.data_dir,
        batch_size=args.batch_size,
        num_workers=args.num_workers,
        split_seed=args.split_seed,
        verbose=not args.no_data_stats,
    )

    test_dataset = test_loader.dataset
    models, weights_info = load_models(
        args.exp,
        device,
        len(test_dataset.class_names),
    )

    if args.exp == "ensemble":
        print("解释对象: exp2 + exp4 概率集成")
    else:
        print(f"解释对象: {args.exp} 单模型")
    for model_exp, weights_path in weights_info:
        print(f"加载权重 {model_exp}: {weights_path}")

    (
        correct_sample,
        wrong_sample,
        wrong_cam,
        wrong_background_ratio,
    ) = find_samples(models, test_loader, device)

    correct_cam = compute_combined_cam(
        models,
        correct_sample["image_tensor"],
        correct_sample["predicted_label"],
        device,
    )

    result_exp = "ensemble" if args.exp == "ensemble" else args.exp
    output_dir = RESULTS_DIR / result_exp / "gradcam"
    output_dir.mkdir(parents=True, exist_ok=True)

    correct_path = output_dir / "correct.png"
    wrong_path = output_dir / "confused_wrong.png"
    save_overlay(correct_sample["image_tensor"], correct_cam, correct_path)
    save_overlay(wrong_sample["image_tensor"], wrong_cam, wrong_path)

    correct_true = test_dataset.class_names[correct_sample["true_label"]]
    correct_pred = test_dataset.class_names[correct_sample["predicted_label"]]
    wrong_true = test_dataset.class_names[wrong_sample["true_label"]]
    wrong_pred = test_dataset.class_names[wrong_sample["predicted_label"]]

    print(
        f"正确样本: 测试集索引={correct_sample['index']} | "
        f"真实标签={correct_true} | 预测标签={correct_pred} | "
        f"置信度={correct_sample['confidence'] * 100:.2f}%"
    )
    print(f"正确样本路径: {correct_sample['image_path']}")
    print(f"正确样本热力图: {correct_path}")

    print(
        f"混淆错误样本: 测试集索引={wrong_sample['index']} | "
        f"真实标签={wrong_true} | 预测标签={wrong_pred} | "
        f"置信度={wrong_sample['confidence'] * 100:.2f}%"
    )
    print(
        f"主体区域激活占比={(1 - wrong_background_ratio) * 100:.2f}% | "
        f"背景区域激活占比={wrong_background_ratio * 100:.2f}%"
    )
    print(f"混淆错误样本路径: {wrong_sample['image_path']}")
    print(f"混淆错误样本热力图: {wrong_path}")


if __name__ == "__main__":
    main()
