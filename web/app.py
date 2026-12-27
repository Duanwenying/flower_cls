"""Flowers102 Flask 推理后端。"""

import io
import sys
from pathlib import Path

import torch
import torch.nn.functional as F
from flask import Flask, jsonify, request, send_from_directory
from PIL import Image, UnidentifiedImageError

# 复用项目 code 目录中的公共配置和验证集预处理
WEB_DIR = Path(__file__).resolve().parent
CODE_DIR = WEB_DIR.parent / "code"
if str(WEB_DIR) not in sys.path:
    sys.path.insert(0, str(WEB_DIR))
if str(CODE_DIR) not in sys.path:
    sys.path.insert(0, str(CODE_DIR))

from common import get_device, load_resnet18, resolve_weights_path
from dataset import CLASS_NAMES, build_transform

try:
    from .class_map import FLOWER_CN_MAP, clean_class_name
    from .flower_info import get_flower_details
except ImportError:
    from class_map import FLOWER_CN_MAP, clean_class_name
    from flower_info import get_flower_details


CLASS_NAMES = [clean_class_name(name) for name in CLASS_NAMES]

app = Flask(__name__)

DEVICE = get_device()
ENSEMBLE_EXPS = ["exp2", "exp4"]
ENSEMBLE_WEIGHTS = []
MODELS = []

for index, exp_name in enumerate(ENSEMBLE_EXPS):
    weights_path = resolve_weights_path(exp_name)
    if not weights_path.is_file():
        raise FileNotFoundError(
            f"找不到 {exp_name} 模型权重: {weights_path}"
        )

    model, checkpoint = load_resnet18(
        weights_path,
        device=DEVICE,
        num_classes=len(CLASS_NAMES),
    )
    model.eval()
    MODELS.append(model)
    ENSEMBLE_WEIGHTS.append((exp_name, weights_path))

    if (
        index == 0
        and isinstance(checkpoint, dict)
        and "class_names" in checkpoint
    ):
        CLASS_NAMES = [
            clean_class_name(name) for name in checkpoint["class_names"]
        ]

# 与验证集、测试集使用完全一致的图片预处理
VALIDATE_TRANSFORM = build_transform("val")


@app.after_request
def add_cors_headers(response):
    """允许浏览器跨域访问 /predict。"""
    response.headers["Access-Control-Allow-Origin"] = "*"
    response.headers["Access-Control-Allow-Headers"] = "Content-Type"
    response.headers["Access-Control-Allow-Methods"] = "GET, POST, OPTIONS"
    return response


@app.route("/")
def index():
    """直接返回单文件前端页面。"""
    return send_from_directory(WEB_DIR, "index.html")


@app.route("/bg.jpg")
def background_image():
    """返回前端页面背景图。"""
    return send_from_directory(WEB_DIR, "bg.jpg")


@app.route("/health")
def health():
    """服务健康检查接口。"""
    return jsonify({"status": "ok"})


@app.route("/classes")
def classes():
    """返回 Flowers102 全部类别与花种资料。"""
    items = []
    for index, raw_name in enumerate(CLASS_NAMES):
        english_name = clean_class_name(raw_name)
        details = get_flower_details(english_name)
        items.append(
            {
                "index": index,
                "cn": FLOWER_CN_MAP.get(english_name, english_name),
                "en": english_name,
                "image": f"static/atlas/{index + 1:03d}.jpg",
                "scientific_name": details["scientific_name"],
                "growth_status": details["growth_status"],
                "growth_habits": details["growth_habits"],
            }
        )
    return jsonify({"count": len(items), "classes": items})


def read_image(file_storage):
    """校验上传文件并转换为 RGB 图片。"""
    file_bytes = file_storage.read()
    if not file_bytes:
        return None, "上传文件为空"

    try:
        with Image.open(io.BytesIO(file_bytes)) as probe:
            probe.verify()
        image = Image.open(io.BytesIO(file_bytes)).convert("RGB")
    except (UnidentifiedImageError, OSError, ValueError):
        return None, "上传文件不是有效图片"

    return image, None


@app.route("/predict", methods=["POST", "OPTIONS"])
def predict():
    """接收 form-data 中的 image 字段并返回 Top3 分类结果。"""
    if request.method == "OPTIONS":
        return jsonify({"ok": True}), 200

    if "image" not in request.files:
        return jsonify({"error": "请求缺少 image 文件字段"}), 400

    uploaded_file = request.files["image"]
    if not uploaded_file or not uploaded_file.filename:
        return jsonify({"error": "上传文件为空"}), 400

    image, error = read_image(uploaded_file)
    if error:
        return jsonify({"error": error}), 400

    input_tensor = VALIDATE_TRANSFORM(image).unsqueeze(0).to(DEVICE)

    with torch.no_grad():
        # exp2 与 exp4 分别输出 logits，并各自做 softmax
        probabilities = None
        for model in MODELS:
            logits = model(input_tensor)
            model_probabilities = F.softmax(logits, dim=1)
            if probabilities is None:
                probabilities = model_probabilities
            else:
                probabilities = probabilities + model_probabilities

        # 对两个模型的概率求平均
        probabilities = probabilities / len(MODELS)

        # 一次性取出集成概率最大的前 3 个类别
        top_probs, top_indices = torch.topk(
            probabilities,
            k=3,
            dim=1,
            largest=True,
            sorted=True,
        )

    raw_probabilities = top_probs.squeeze(0).tolist()
    top_indices_list = top_indices.squeeze(0).tolist()

    # 概率乘以 100 并保留两位小数
    confidences = [
        round(float(probability) * 100, 2)
        for probability in raw_probabilities
    ]

    # 打印原始概率和对应英文类别
    english_names = [
        clean_class_name(CLASS_NAMES[index])
        for index in top_indices_list
    ]
    print(
        f"Ensemble Top3 raw probabilities: "
        f"{[float(p) for p in raw_probabilities]}"
    )
    print(f"Top3 English classes: {english_names}")

    # 用类别索引的英文名查询中文名称
    top3 = []
    for english_name, confidence in zip(english_names, confidences):
        chinese_name = FLOWER_CN_MAP.get(english_name, english_name)
        top3.append(
            {
                "cn": chinese_name,
                "en": english_name,
                "conf": confidence,
            }
        )

    main_details = get_flower_details(top3[0]["en"])

    # 组装返回 JSON
    return jsonify(
        {
            "main_name": top3[0]["cn"],
            "main_en": top3[0]["en"],
            "scientific_name": main_details["scientific_name"],
            "growth_status": main_details["growth_status"],
            "growth_habits": main_details["growth_habits"],
            "conf": top3[0]["conf"],
            "top3": top3,
        }
    )


if __name__ == "__main__":
    print(f"使用设备: {DEVICE}")
    for exp_name, weights_path in ENSEMBLE_WEIGHTS:
        print(f"加载集成权重 {exp_name}: {weights_path}")
    app.run(host="0.0.0.0", port=5000, debug=False)
