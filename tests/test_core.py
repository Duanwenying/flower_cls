"""Core regression tests for data, image, metrics and plant APIs."""

import atexit
import io
import os
import sys
import tempfile
import unittest
from datetime import timedelta
from pathlib import Path

from flask import Flask
from PIL import Image


PROJECT_ROOT = Path(__file__).resolve().parents[1]
WEB_DIR = PROJECT_ROOT / "web"
if str(PROJECT_ROOT) not in sys.path:
    sys.path.insert(0, str(PROJECT_ROOT))
if str(WEB_DIR) not in sys.path:
    sys.path.insert(0, str(WEB_DIR))

TEMP_DIRECTORY = tempfile.TemporaryDirectory(prefix="flower_cls_tests_")
atexit.register(TEMP_DIRECTORY.cleanup)
os.environ["PLANTS_DB_PATH"] = str(
    Path(TEMP_DIRECTORY.name) / "plants-test.db"
)

from code.dataset import split_samples
from code.metrics import calculate_top3_accuracy
from image_utils import (
    MAX_IMAGE_BYTES,
    inspect_image_bytes,
    read_limited_bytes,
)
from plant_store import (
    database_connection,
    get_reminders,
    utc_now,
)
from plants import plant_bp


class FakeUpload:
    """Minimal upload object that returns a requested amount of bytes."""

    def __init__(self, filename, size):
        self.filename = filename
        self.size = size

    def read(self, amount=-1):
        return b"x" * (amount if amount >= 0 else self.size)


class UtilityTests(unittest.TestCase):
    def test_split_is_deterministic_stratified_and_disjoint(self):
        samples = [
            (Path(f"class-{label}-{index}.jpg"), label)
            for label in range(102)
            for index in range(10)
        ]

        first = split_samples(samples, seed=42)
        second = split_samples(samples, seed=42)

        self.assertEqual(
            [len(part) for part in first],
            [714, 153, 153],
        )
        self.assertEqual(first, second)

        paths = [
            {path for path, _ in part}
            for part in first
        ]
        self.assertFalse(paths[0] & paths[1])
        self.assertFalse(paths[0] & paths[2])
        self.assertFalse(paths[1] & paths[2])

    def test_top3_accuracy(self):
        result = calculate_top3_accuracy(
            [0, 1, 2, 3],
            [[0, 4, 5], [6, 7, 8], [2, 1, 0], [3, 4, 5]],
        )
        self.assertEqual(result, 75.0)

    def test_image_validation_rejects_tiff_and_accepts_png(self):
        tiff_buffer = io.BytesIO()
        Image.new("RGB", (8, 8), "red").save(
            tiff_buffer,
            format="TIFF",
        )
        metadata, error = inspect_image_bytes(tiff_buffer.getvalue())
        self.assertIsNone(metadata)
        self.assertIn("仅支持", error)

        png_buffer = io.BytesIO()
        Image.new("RGB", (8, 8), "green").save(
            png_buffer,
            format="PNG",
        )
        metadata, error = inspect_image_bytes(png_buffer.getvalue())
        self.assertIsNone(error)
        self.assertEqual(metadata["mime"], "image/png")

    def test_upload_size_limit_is_checked_before_decode(self):
        upload = FakeUpload("large.jpg", MAX_IMAGE_BYTES + 1)
        image_bytes, error = read_limited_bytes(upload)
        self.assertIsNone(image_bytes)
        self.assertIn("不能超过 10MB", error)


class PlantApiTests(unittest.TestCase):
    @classmethod
    def setUpClass(cls):
        cls.app = Flask(__name__)
        cls.app.register_blueprint(plant_bp)
        cls.app.config.update(
            TESTING=True,
            MAX_CONTENT_LENGTH=12 * 1024 * 1024,
        )
        cls.client = cls.app.test_client()

    def setUp(self):
        with database_connection() as connection:
            connection.execute("DELETE FROM growth_records")
            connection.execute("DELETE FROM watering_logs")
            connection.execute("DELETE FROM plants")

    def create_plant(
        self,
        culture_type="soil",
        last_watering_at=None,
    ):
        data = {
            "flower_name": "lotus",
            "nickname": "测试植物",
            "location": "窗台",
            "watering_cycle_days": "7",
            "culture_type": culture_type,
            "remind_time": "08:00",
        }
        if last_watering_at is not None:
            data["last_watering_at"] = last_watering_at.isoformat()
        response = self.client.post("/plants", data=data)
        self.assertEqual(response.status_code, 201)
        return response.get_json()["plant"]

    def test_json_endpoints_reject_array_bodies(self):
        plant = self.create_plant()
        paths = [
            f"/plants/{plant['id']}/water",
            f"/plants/{plant['id']}/care",
            f"/plants/{plant['id']}/settings",
            f"/plants/{plant['id']}/status",
        ]
        for path in paths:
            with self.subTest(path=path):
                response = self.client.post(path, json=[1])
                self.assertEqual(response.status_code, 400)
                self.assertIsInstance(response.get_json(), dict)
                self.assertIn("error", response.get_json())

    def test_invalid_json_body_is_rejected(self):
        plant = self.create_plant()
        response = self.client.post(
            f"/plants/{plant['id']}/water",
            data="{not-json",
            content_type="application/json",
        )
        self.assertEqual(response.status_code, 400)
        self.assertIn("有效的 JSON", response.get_json()["error"])

    def test_hydroponic_water_checkin_uses_change_water_label(self):
        plant = self.create_plant(culture_type="hydroponic")
        response = self.client.post(
            f"/plants/{plant['id']}/water",
            json={},
        )
        self.assertEqual(response.status_code, 200)
        history = response.get_json()["history"]
        self.assertEqual(history[0]["care_type"], "change_water")
        self.assertEqual(history[0]["note"], "完成换水")

    def test_growth_image_rejects_tiff_and_preserves_png_mime(self):
        plant = self.create_plant()

        tiff_buffer = io.BytesIO()
        Image.new("RGB", (8, 8), "red").save(
            tiff_buffer,
            format="TIFF",
        )
        response = self.client.post(
            f"/plants/{plant['id']}/growth",
            data={
                "note": "TIFF",
                "recorded_at_iso": "2026-01-01T00:00:00Z",
                "image": (io.BytesIO(tiff_buffer.getvalue()), "x.tiff"),
            },
            content_type="multipart/form-data",
        )
        self.assertEqual(response.status_code, 400)

        png_buffer = io.BytesIO()
        Image.new("RGB", (8, 8), "green").save(
            png_buffer,
            format="PNG",
        )
        response = self.client.post(
            f"/plants/{plant['id']}/growth",
            data={
                "note": "PNG",
                "recorded_at_iso": "2026-01-01T00:00:00Z",
                "image": (io.BytesIO(png_buffer.getvalue()), "x.png"),
            },
            content_type="multipart/form-data",
        )
        self.assertEqual(response.status_code, 201)
        record_id = response.get_json()["record"]["id"]
        image_response = self.client.get(
            f"/plants/{plant['id']}/growth/{record_id}/image"
        )
        self.assertEqual(image_response.status_code, 200)
        self.assertEqual(image_response.content_type, "image/png")

    def test_settings_rejects_non_string_fields(self):
        plant = self.create_plant()
        cases = [
            ({"nickname": 123}, "必须是字符串"),
            ({"watering_cycle_days": True}, "整数天数"),
            ({"watering_cycle_days": 7.5}, "整数天数"),
        ]
        for payload, expected in cases:
            with self.subTest(payload=payload):
                response = self.client.post(
                    f"/plants/{plant['id']}/settings",
                    json=payload,
                )
                self.assertEqual(response.status_code, 400)
                self.assertIn(expected, response.get_json()["error"])

    def test_reminder_includes_due_time_in_final_seconds(self):
        last_watering = utc_now() - timedelta(days=7) + timedelta(seconds=20)
        plant = self.create_plant(last_watering_at=last_watering)

        reminders = get_reminders(within_days=1)
        due_ids = {item["id"] for item in reminders["due_soon"]}
        self.assertIn(plant["id"], due_ids)


if __name__ == "__main__":
    unittest.main()
