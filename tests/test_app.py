import io
import os
import unittest

from app import app


class VivasayiPortalTests(unittest.TestCase):
    def setUp(self):
        os.environ["GEMINI_API_KEY"] = ""
        app.testing = True
        self.client = app.test_client()

    def test_home_page_renders(self):
        res = self.client.get("/")
        self.assertEqual(res.status_code, 200)
        self.assertIn(b"National Agriculture Portal", res.data)
        self.assertIn(b"Vivasayi", res.data)

    def test_chat_greeting_english(self):
        res = self.client.post("/chat", json={"message": "hi", "lang": "en"})
        self.assertEqual(res.status_code, 200)
        data = res.get_json()
        self.assertIn("Vivasayi AI Expert", data["reply"])

    def test_chat_crop_topic_and_multilingual(self):
        res_rice = self.client.post("/chat", json={"message": "rice brown spot", "lang": "en"})
        self.assertEqual(res_rice.status_code, 200)
        self.assertIn("Brown Spot", res_rice.get_json()["reply"])

        res_ta = self.client.post("/chat", json={"message": "hi", "lang": "ta"})
        self.assertEqual(res_ta.status_code, 200)
        self.assertIn("விவசாயி", res_ta.get_json()["reply"])

    def test_diagnose_valid_png_upload(self):
        png_bytes = b"\x89PNG\r\n\x1a\n" + b"\x00" * 32
        res = self.client.post(
            "/diagnose",
            data={"file": (io.BytesIO(png_bytes), "rice_brown_spot.png")},
            content_type="multipart/form-data",
        )
        self.assertEqual(res.status_code, 200)
        payload = res.get_json()
        self.assertEqual(payload["status"], "success")
        self.assertEqual(payload["result"]["disease"], "Brown Spot (Bipolaris oryzae)")
        self.assertEqual(payload["result"]["confidence"], "91.8%")

    def test_diagnose_rejects_invalid_file(self):
        res = self.client.post(
            "/diagnose",
            data={"file": (io.BytesIO(b"not an image"), "notes.txt")},
            content_type="multipart/form-data",
        )
        self.assertEqual(res.status_code, 400)
        payload = res.get_json()
        self.assertEqual(payload["status"], "error")
        self.assertEqual(payload["message"], "Invalid Image Upload")


if __name__ == "__main__":
    unittest.main()
