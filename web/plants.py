"""Flask routes for the local plant archive and watering reminders."""

import re
import sqlite3

from flask import Blueprint, Response, jsonify, request

try:
    from .plant_store import (
        create_growth_record,
        create_plant,
        get_growth_image,
        get_growth_records,
        get_plant,
        get_plant_image,
        get_reminders,
        get_watering_logs,
        list_plants,
        parse_datetime,
        record_care,
        record_watering,
        set_plant_status,
        update_plant_settings,
    )
except ImportError:
    from plant_store import (
        create_growth_record,
        create_plant,
        get_growth_image,
        get_growth_records,
        get_plant,
        get_plant_image,
        get_reminders,
        get_watering_logs,
        list_plants,
        parse_datetime,
        record_care,
        record_watering,
        set_plant_status,
        update_plant_settings,
    )

try:
    from .image_utils import inspect_image_bytes, read_limited_bytes
except ImportError:
    from image_utils import inspect_image_bytes, read_limited_bytes


plant_bp = Blueprint("plants", __name__)
CARE_TYPE_LABELS = {
    "watering": "浇水",
    "change_water": "换水",
    "fertilizing": "施肥",
    "pruning": "修剪",
    "pest_control": "杀虫打药",
    "repotting": "换盆",
    "nutrient_solution": "添加营养液",
    "other": "其他养护",
}
ALLOWED_CULTURE_TYPES = {"soil", "hydroponic"}
HYDROPONIC_ACTIONS = {"change_water", "nutrient_solution"}


@plant_bp.errorhandler(sqlite3.Error)
def handle_sqlite_error(error):
    print(f"植物档案数据库异常: {type(error).__name__}")
    return jsonify({"error": "本地植物档案读写失败，请稍后重试"}), 500


def json_error(message, status=400):
    return jsonify({"error": message}), status


def read_json_object():
    """读取 JSON 对象；空请求体视为空对象，非法 JSON 返回错误。"""
    if not request.get_data(cache=True):
        return {}, None
    payload = request.get_json(silent=True)
    if payload is None:
        return None, "请求体必须是有效的 JSON 对象"
    if not isinstance(payload, dict):
        return None, "请求体必须是 JSON 对象"
    return payload, None


def get_text_field(payload, field, default=""):
    """读取可选字符串字段，并拒绝数字、数组和对象等错误类型。"""
    value = payload.get(field, default)
    if value is None:
        return "", None
    if not isinstance(value, str):
        return None, f"{field} 必须是字符串"
    return value.strip(), None


def normalize_remind_time(value):
    text = str(value or "").strip()
    match = re.fullmatch(r"([01]\d|2[0-3]):([0-5]\d)", text)
    return text if match else None


def read_plant_image(file_storage):
    """Validate an optional plant image and return its bytes and MIME type."""
    if not file_storage or not file_storage.filename:
        return None, "image/jpeg", None

    image_bytes, error = read_limited_bytes(file_storage)
    if error:
        return None, None, error
    metadata, error = inspect_image_bytes(image_bytes)
    if error:
        return None, None, error
    return image_bytes, metadata["mime"], None


def plant_with_history(plant_id):
    plant = get_plant(plant_id)
    if not plant:
        return None
    return {
        "plant": plant,
        "history": get_watering_logs(plant_id),
        "growth": get_growth_records(plant_id),
    }


@plant_bp.route("/plants", methods=["GET", "POST", "OPTIONS"])
def plants_collection():
    """List plants or add a new plant to the local archive."""
    if request.method == "OPTIONS":
        return jsonify({"ok": True}), 200

    if request.method == "GET":
        status = request.args.get("status", "").strip().lower()
        if status not in ("", "alive", "archived"):
            return json_error("status 只能是 alive 或 archived")
        return jsonify({"plants": list_plants(status or None)})

    flower_name = request.form.get("flower_name", "").strip()
    nickname = request.form.get("nickname", "").strip()
    location = request.form.get("location", "").strip()
    cycle_raw = request.form.get("watering_cycle_days", "7").strip()
    last_water_raw = request.form.get("last_watering_at", "").strip()
    culture_type = request.form.get("culture_type", "soil").strip().lower()
    remind_time = normalize_remind_time(
        request.form.get("remind_time", "08:00")
    )

    if not flower_name:
        return json_error("请填写花卉名称")
    if len(flower_name) > 100:
        return json_error("花卉名称不能超过 100 个字符")
    if len(nickname) > 50:
        return json_error("昵称不能超过 50 个字符")
    if len(location) > 100:
        return json_error("位置不能超过 100 个字符")
    if culture_type not in ALLOWED_CULTURE_TYPES:
        return json_error("栽培方式只能是土培或水培")
    if not remind_time:
        return json_error("建议养护时间格式应为 HH:MM")

    try:
        watering_cycle_days = int(cycle_raw)
    except (TypeError, ValueError):
        return json_error("浇水周期必须是整数天数")
    if not 1 <= watering_cycle_days <= 365:
        return json_error("浇水周期应在 1 到 365 天之间")

    try:
        last_watering_at = (
            parse_datetime(last_water_raw) if last_water_raw else None
        )
    except ValueError:
        return json_error("上次浇水时间格式无效")

    image_bytes, image_mime, image_error = read_plant_image(
        request.files.get("image")
    )
    if image_error:
        return json_error(image_error)

    plant = create_plant(
        flower_name=flower_name,
        nickname=nickname,
        location=location,
        last_watering_at=last_watering_at,
        watering_cycle_days=watering_cycle_days,
        image_bytes=image_bytes,
        image_mime=image_mime,
        culture_type=culture_type,
        remind_time=remind_time,
    )
    return jsonify({"plant": plant}), 201


@plant_bp.route("/plants/<int:plant_id>", methods=["GET", "OPTIONS"])
def plant_detail(plant_id):
    """Return one plant and its watering history."""
    if request.method == "OPTIONS":
        return jsonify({"ok": True}), 200

    data = plant_with_history(plant_id)
    if not data:
        return json_error("植物档案不存在", 404)
    return jsonify(data)


@plant_bp.route("/plants/<int:plant_id>/image", methods=["GET"])
def plant_image(plant_id):
    """Serve the locally stored plant image."""
    image_bytes, image_mime = get_plant_image(plant_id)
    if image_bytes is None:
        return json_error("植物图片不存在", 404)
    return Response(
        image_bytes,
        mimetype=image_mime or "image/jpeg",
        headers={"Cache-Control": "no-store"},
    )


@plant_bp.route(
    "/plants/<int:plant_id>/water",
    methods=["POST", "OPTIONS"],
)
def water_plant(plant_id):
    """Record a watering check-in and refresh the plant's reminder."""
    if request.method == "OPTIONS":
        return jsonify({"ok": True}), 200

    plant = get_plant(plant_id)
    if not plant:
        return json_error("植物档案不存在", 404)
    if plant["status"] != "alive":
        return json_error("已归档植物不能打卡，请先恢复为存活状态", 409)

    payload, payload_error = read_json_object()
    if payload_error:
        return json_error(payload_error)
    note, payload_error = get_text_field(payload, "note")
    if payload_error:
        return json_error(payload_error)
    if len(note) > 100:
        return json_error("打卡备注不能超过 100 个字符")

    action_label = "换水" if plant["culture_type"] == "hydroponic" else "浇水"
    updated = record_watering(
        plant_id,
        note=note or f"完成{action_label}",
    )
    return jsonify(
        {
            "plant": updated,
            "history": get_watering_logs(plant_id),
            "growth": get_growth_records(plant_id),
        }
    )


@plant_bp.route(
    "/plants/<int:plant_id>/care",
    methods=["POST", "OPTIONS"],
)
def record_plant_care(plant_id):
    """Record a care action such as watering, pruning, or fertilizing."""
    if request.method == "OPTIONS":
        return jsonify({"ok": True}), 200

    plant = get_plant(plant_id)
    if not plant:
        return json_error("植物档案不存在", 404)
    if plant["status"] != "alive":
        return json_error("已归档植物不能新增养护记录", 409)

    payload, payload_error = read_json_object()
    if payload_error:
        return json_error(payload_error)
    care_type, payload_error = get_text_field(payload, "care_type")
    if payload_error:
        return json_error(payload_error)
    if care_type not in CARE_TYPE_LABELS:
        return json_error("不支持的养护类型")
    if care_type == "watering" and plant["culture_type"] != "soil":
        return json_error("水培植物请选择换水")
    if (
        care_type in HYDROPONIC_ACTIONS
        and plant["culture_type"] != "hydroponic"
    ):
        return json_error("该操作仅适用于水培植物")

    note, payload_error = get_text_field(payload, "note")
    if payload_error:
        return json_error(payload_error)
    if len(note) > 200:
        return json_error("养护备注不能超过 200 个字符")
    try:
        cared_at = (
            parse_datetime(payload.get("cared_at"))
            if payload.get("cared_at")
            else None
        )
    except ValueError:
        return json_error("养护时间格式无效")

    updated = record_care(
        plant_id,
        care_type=care_type,
        note=note or CARE_TYPE_LABELS[care_type],
        cared_at=cared_at,
    )
    return jsonify(
        {
            "plant": updated,
            "history": get_watering_logs(plant_id),
            "growth": get_growth_records(plant_id),
        }
    )


@plant_bp.route(
    "/plants/<int:plant_id>/growth",
    methods=["POST", "OPTIONS"],
)
def add_growth_record(plant_id):
    """Add a photo and/or text entry to the plant growth timeline."""
    if request.method == "OPTIONS":
        return jsonify({"ok": True}), 200

    plant = get_plant(plant_id)
    if not plant:
        return json_error("植物档案不存在", 404)

    note = request.form.get("note", "").strip()
    if len(note) > 300:
        return json_error("成长记录文字不能超过 300 个字符")
    recorded_raw = request.form.get("recorded_at", "").strip()
    try:
        recorded_at = (
            parse_datetime(recorded_raw)
            if recorded_raw
            else parse_datetime(
                request.form.get("recorded_at_iso", "")
            )
        )
    except ValueError:
        return json_error("记录时间格式无效")
    if recorded_at is None:
        return json_error("缺少记录时间")

    image_bytes, image_mime, image_error = read_plant_image(
        request.files.get("image")
    )
    if image_error:
        return json_error(image_error)
    if not note and image_bytes is None:
        return json_error("请填写成长文字或上传一张照片")

    record = create_growth_record(
        plant_id,
        recorded_at=recorded_at,
        note=note,
        image_bytes=image_bytes,
        image_mime=image_mime,
    )
    return jsonify(
        {
            "record": record,
            "growth": get_growth_records(plant_id),
        }
    ), 201


@plant_bp.route(
    "/plants/<int:plant_id>/growth/<int:record_id>/image",
    methods=["GET"],
)
def growth_image(plant_id, record_id):
    """Serve a stored growth diary photo."""
    records = get_growth_records(plant_id)
    if not any(record["id"] == record_id for record in records):
        return json_error("成长记录不存在", 404)
    image_bytes, image_mime = get_growth_image(record_id)
    if image_bytes is None:
        return json_error("成长照片不存在", 404)
    return Response(
        image_bytes,
        mimetype=image_mime or "image/jpeg",
        headers={"Cache-Control": "no-store"},
    )


@plant_bp.route(
    "/plants/<int:plant_id>/settings",
    methods=["POST", "OPTIONS"],
)
def update_settings(plant_id):
    """Update nickname, location, culture type, cycle, and reminder time."""
    if request.method == "OPTIONS":
        return jsonify({"ok": True}), 200

    plant = get_plant(plant_id)
    if not plant:
        return json_error("植物档案不存在", 404)

    payload, payload_error = read_json_object()
    if payload_error:
        return json_error(payload_error)
    nickname, payload_error = get_text_field(
        payload,
        "nickname",
        plant["nickname"],
    )
    if payload_error:
        return json_error(payload_error)
    location, payload_error = get_text_field(
        payload,
        "location",
        plant["location"],
    )
    if payload_error:
        return json_error(payload_error)
    culture_type, payload_error = get_text_field(
        payload,
        "culture_type",
        plant["culture_type"],
    )
    if payload_error:
        return json_error(payload_error)
    culture_type = culture_type.lower()
    remind_time = normalize_remind_time(
        payload.get("remind_time", plant["remind_time"])
    )
    cycle_value = payload.get(
        "watering_cycle_days",
        plant["watering_cycle_days"],
    )
    if isinstance(cycle_value, (bool, float)):
        return json_error("养护周期必须是整数天数")
    try:
        cycle = int(cycle_value)
    except (TypeError, ValueError):
        return json_error("养护周期必须是整数天数")

    if len(nickname) > 50:
        return json_error("昵称不能超过 50 个字符")
    if len(location) > 100:
        return json_error("位置不能超过 100 个字符")
    if not 1 <= cycle <= 365:
        return json_error("养护周期应在 1 到 365 天之间")
    if culture_type not in ALLOWED_CULTURE_TYPES:
        return json_error("栽培方式只能是土培或水培")
    if not remind_time:
        return json_error("建议养护时间格式应为 HH:MM")

    updated = update_plant_settings(
        plant_id,
        nickname=nickname,
        location=location,
        watering_cycle_days=cycle,
        culture_type=culture_type,
        remind_time=remind_time,
    )
    return jsonify({"plant": updated})


@plant_bp.route(
    "/plants/<int:plant_id>/status",
    methods=["POST", "OPTIONS"],
)
def update_plant_status(plant_id):
    """Archive or restore one plant."""
    if request.method == "OPTIONS":
        return jsonify({"ok": True}), 200

    payload, payload_error = read_json_object()
    if payload_error:
        return json_error(payload_error)
    status, payload_error = get_text_field(payload, "status")
    if payload_error:
        return json_error(payload_error)
    status = status.lower()
    if status not in ("alive", "archived"):
        return json_error("状态只能是 alive 或 archived")

    updated = set_plant_status(plant_id, status)
    if not updated:
        return json_error("植物档案不存在", 404)
    return jsonify({"plant": updated})


@plant_bp.route("/reminders", methods=["GET"])
def reminders():
    """Return overdue and upcoming care reminders for alive plants."""
    raw_days = request.args.get("within_days", "3").strip()
    try:
        within_days = int(raw_days)
    except ValueError:
        return json_error("within_days 必须是整数")
    if not 1 <= within_days <= 30:
        return json_error("within_days 应在 1 到 30 之间")
    return jsonify(get_reminders(within_days=within_days))
