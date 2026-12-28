"""Flowers102 Flask 推理后端。"""

import json
import math
import os
import re
import sys
import urllib.error
import urllib.request
from pathlib import Path

import torch
import torch.nn.functional as F
from flask import Flask, jsonify, request, send_from_directory

# 复用项目 code 目录中的公共配置和验证集预处理
WEB_DIR = Path(__file__).resolve().parent
CODE_DIR = WEB_DIR.parent / "code"
if str(WEB_DIR) not in sys.path:
    sys.path.insert(0, str(WEB_DIR))
if str(CODE_DIR) not in sys.path:
    sys.path.insert(0, str(CODE_DIR))

from common import get_device, load_resnet18, resolve_weights_path
from dataset import CLASS_NAMES, build_transform
from image_utils import load_rgb_image, read_limited_bytes

try:
    from .class_map import FLOWER_CN_MAP, clean_class_name
    from .flower_info import get_flower_details, get_local_care_advice
    from .plants import plant_bp
except ImportError:
    from class_map import FLOWER_CN_MAP, clean_class_name
    from flower_info import get_flower_details, get_local_care_advice
    from plants import plant_bp


CLASS_NAMES = [clean_class_name(name) for name in CLASS_NAMES]
CARE_FIELD_NAMES = (
    "light",
    "watering",
    "temperature",
    "fertilizing",
    "pest_control",
)
CARE_FALLBACK_MESSAGE = "养护建议暂时无法生成"
MAX_REQUEST_BYTES = 12 * 1024 * 1024

app = Flask(__name__)
app.register_blueprint(plant_bp)
app.config["MAX_CONTENT_LENGTH"] = MAX_REQUEST_BYTES


def get_allowed_cors_origins():
    """读取显式配置的跨域来源；默认仅允许同源访问。"""
    raw_origins = os.getenv("CORS_ORIGINS", "")
    return {
        origin.strip()
        for origin in raw_origins.split(",")
        if origin.strip()
    }


ALLOWED_CORS_ORIGINS = get_allowed_cors_origins()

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

VALID_CLASS_NAMES = set(CLASS_NAMES)

# 与验证集、测试集使用完全一致的图片预处理
VALIDATE_TRANSFORM = build_transform("val")


@app.after_request
def add_cors_headers(response):
    """仅对显式允许的来源返回跨域头，并补充基础安全响应头。"""
    origin = request.headers.get("Origin")
    allow_origin = None
    if "*" in ALLOWED_CORS_ORIGINS:
        allow_origin = "*"
    elif origin and origin in ALLOWED_CORS_ORIGINS:
        allow_origin = origin

    if allow_origin:
        response.headers["Access-Control-Allow-Origin"] = allow_origin
        response.headers["Access-Control-Allow-Headers"] = "Content-Type"
        response.headers["Access-Control-Allow-Methods"] = "GET, POST, OPTIONS"
        if allow_origin != "*":
            response.headers.add("Vary", "Origin")

    response.headers["X-Content-Type-Options"] = "nosniff"
    response.headers["X-Frame-Options"] = "DENY"
    response.headers["Referrer-Policy"] = "no-referrer"
    return response


@app.errorhandler(413)
def request_too_large(_error):
    """返回 JSON 格式的上传大小错误。"""
    return (
        jsonify(
            {
                "error": (
                    f"请求体不能超过 "
                    f"{MAX_REQUEST_BYTES // (1024 * 1024)}MB"
                )
            }
        ),
        413,
    )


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
    file_bytes, error = read_limited_bytes(file_storage)
    if error:
        return None, error
    return load_rgb_image(file_bytes)


def clamp_percentage(value):
    """Convert a value to a finite percentage in the range 0-100."""
    try:
        number = float(value)
    except (TypeError, ValueError):
        return 0.0
    if not math.isfinite(number):
        return 0.0
    return round(min(100.0, max(0.0, number)), 2)


def sanitize_care_request(payload):
    """整理识别结果，只保留生成养护建议需要的字段。"""
    if not isinstance(payload, dict):
        return None, "请求体必须是 JSON 对象"

    raw_name = payload.get("main_en") or payload.get("class_name")
    if raw_name is None or not str(raw_name).strip():
        return None, "缺少花卉类别"

    main_en = clean_class_name(raw_name)
    if main_en not in VALID_CLASS_NAMES:
        return None, "不支持的花卉类别"
    main_name = FLOWER_CN_MAP.get(main_en, main_en)
    confidence = clamp_percentage(payload.get("conf", 0))

    top3 = []
    raw_top3 = payload.get("top3")
    if isinstance(raw_top3, list):
        for item in raw_top3[:3]:
            if not isinstance(item, dict):
                continue
            english_name = clean_class_name(item.get("en") or "")
            if english_name not in VALID_CLASS_NAMES:
                continue
            top3.append(
                {
                    "cn": FLOWER_CN_MAP.get(english_name, english_name),
                    "en": english_name,
                    "conf": clamp_percentage(item.get("conf", 0)),
                }
            )

    return (
        {
            "main_name": main_name,
            "main_en": main_en,
            "conf": confidence,
            "top3": top3,
        },
        None,
    )


def get_llm_settings():
    """从环境变量读取 OpenAI 兼容接口配置，不记录 API Key。"""
    api_key = (
        os.getenv("LLM_API_KEY")
        or os.getenv("DEEPSEEK_API_KEY")
        or ""
    ).strip()
    api_url = os.getenv("LLM_API_URL", "").strip()
    if not api_url:
        base_url = os.getenv(
            "LLM_API_BASE",
            "https://api.deepseek.com",
        ).strip().rstrip("/")
        api_url = f"{base_url}/chat/completions"

    model = os.getenv("LLM_MODEL", "deepseek-chat").strip()
    try:
        timeout = float(os.getenv("LLM_TIMEOUT", "15"))
    except ValueError:
        timeout = 15.0
    timeout = max(3.0, min(timeout, 60.0))
    return api_key, api_url, model, timeout


def parse_care_advice(content):
    """从大模型返回文本中提取并校验固定五项养护建议。"""
    if not isinstance(content, str):
        return None

    text = content.strip()
    start = text.find("{")
    end = text.rfind("}")
    if start < 0 or end <= start:
        return None

    try:
        payload = json.loads(text[start : end + 1])
    except json.JSONDecodeError:
        return None

    advice = {}
    for field in CARE_FIELD_NAMES:
        value = payload.get(field)
        if not isinstance(value, str) or not value.strip():
            return None
        compact = re.sub(r"\s+", " ", value).strip()
        advice[field] = compact[:120]
    return advice


def call_llm_for_care(recognition):
    """调用大模型生成五项养护建议，未配置或调用失败时返回 None。"""
    api_key, api_url, model, timeout = get_llm_settings()
    if not api_key:
        print("LLM_API_KEY 未配置，跳过在线养护建议生成。")
        return None

    system_prompt = (
        "你是花卉养护助手。请根据用户提供的识别类别、置信度和Top3候选，"
        "生成简洁、审慎、适合网页卡片展示的中文养护建议。"
        "如果Top1与Top2置信度接近，需要提醒可能存在识别混淆。"
        "不要给出食用、药用或毒性结论。"
        "只返回一个JSON对象，不能使用Markdown代码块。"
        "JSON必须且只能包含light、watering、temperature、fertilizing、"
        "pest_control五个字符串字段，每项不超过50个汉字。"
    )
    user_prompt = json.dumps(recognition, ensure_ascii=False)
    request_body = json.dumps(
        {
            "model": model,
            "messages": [
                {"role": "system", "content": system_prompt},
                {"role": "user", "content": user_prompt},
            ],
            "temperature": 0.2,
            "max_tokens": 500,
        },
        ensure_ascii=False,
    ).encode("utf-8")
    request = urllib.request.Request(
        api_url,
        data=request_body,
        headers={
            "Authorization": f"Bearer {api_key}",
            "Content-Type": "application/json",
        },
        method="POST",
    )

    try:
        with urllib.request.urlopen(request, timeout=timeout) as response:
            response_payload = json.loads(
                response.read(1_000_000).decode("utf-8")
            )
        content = response_payload["choices"][0]["message"]["content"]
        return parse_care_advice(content)
    except urllib.error.HTTPError as error:
        print(f"养护建议大模型调用失败，HTTP 状态码: {error.code}")
    except (KeyError, IndexError, TypeError, ValueError, OSError) as error:
        print(f"养护建议大模型调用失败: {type(error).__name__}")
    return None


@app.route("/care", methods=["POST", "OPTIONS"])
def care_advice():
    """优先返回本地养护资料，没有时调用大模型生成。"""
    if request.method == "OPTIONS":
        return jsonify({"ok": True}), 200

    recognition, error = sanitize_care_request(
        request.get_json(silent=True)
    )
    if error:
        return jsonify({"error": error}), 400

    local_advice = get_local_care_advice(recognition["main_en"])
    if local_advice:
        return jsonify(
            {
                "available": True,
                "source": "local",
                "advice": local_advice,
            }
        )

    advice = call_llm_for_care(recognition)
    if not advice:
        return jsonify(
            {
                "available": False,
                "source": "unavailable",
                "message": CARE_FALLBACK_MESSAGE,
            }
        )

    return jsonify(
        {
            "available": True,
            "source": "llm",
            "advice": advice,
        }
    )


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
    host = os.getenv("FLOWER_HOST", "127.0.0.1").strip() or "127.0.0.1"
    try:
        port = int(os.getenv("FLOWER_PORT", "5000"))
    except ValueError:
        port = 5000
    app.run(host=host, port=port, debug=False)
