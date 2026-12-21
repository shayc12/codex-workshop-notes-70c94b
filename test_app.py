import json
import os
import tempfile
import unittest
from contextlib import ExitStack
from pathlib import Path
from unittest.mock import patch

from app import app


class StorageTest(unittest.TestCase):
    def setUp(self):
        stack = ExitStack()
        self.addCleanup(stack.close)
        self.directory = Path(stack.enter_context(tempfile.TemporaryDirectory())) / "notes"
        stack.enter_context(patch.dict(app.config, TESTING=True, NOTES_DIR=self.directory))
        stack.enter_context(patch.dict(os.environ, clear=True))
        self.sdk = stack.enter_context(patch("app.boto3.client"))
        self.client = app.test_client()
        self.note = {"title": "Café", "content": "Hello, 世界!"}
        expected = {**self.note, "category": "general"}
        self.body = json.dumps(expected, ensure_ascii=False, indent=2).encode("utf-8")

    def save(self):
        response = self.client.post("/notes", data=self.note)
        self.assertEqual(response.status_code, 201)
        key = response.json["key"]
        self.assertRegex(key, r"^notes/[0-9a-f]{32}\.json$")
        return key

    def test_local(self):
        key = self.save()
        self.assertEqual((self.directory.parent / key).read_bytes(), self.body)
        self.assertNotEqual(key, self.save())
        self.sdk.assert_not_called()

    def test_s3(self):
        os.environ["S3_BUCKET"] = "jblabs-mock"
        key = self.save()
        self.sdk.assert_called_once_with("s3")
        self.sdk.return_value.put_object.assert_called_once_with(
            Bucket="jblabs-mock", Key=key, Body=self.body, ContentType="application/json"
        )
        self.assertNotEqual(key, self.save())
        self.assertFalse(self.directory.exists())

    def test_categories(self):
        form = self.client.get("/").text
        self.assertIn('name="category"', form)
        for category in ("general", "work", "personal"):
            self.assertIn(f'<option value="{category}">', form)
            data = {**self.note, "category": category}
            result = self.client.post("/notes", data=data)
            self.assertEqual(result.status_code, 201)
            path = self.directory.parent / result.json["key"]
            self.assertEqual(json.loads(path.read_bytes()), data)
        self.sdk.assert_not_called()

    def test_browser_save_redirects_and_lists_local_note(self):
        response = self.client.post(
            "/notes",
            data={**self.note, "category": "work"},
            headers={"Accept": "text/html"},
        )
        self.assertEqual(response.status_code, 303)
        self.assertRegex(response.headers["Location"], r"^\./\?saved=[0-9a-f]{32}$")
        saved_id = response.headers["Location"].split("=", 1)[1]
        page = self.client.get(f"/?saved={saved_id}")
        self.assertEqual(page.status_code, 200)
        self.assertIn(b"Note saved successfully.", page.data)
        self.assertIn(self.note["title"].encode(), page.data)
        self.assertIn(self.note["content"].encode(), page.data)
        self.sdk.assert_not_called()

    def test_s3_work(self):
        os.environ["S3_BUCKET"] = "jblabs-mock"
        data = {**self.note, "category": "work"}
        result = self.client.post("/notes", data=data)
        self.assertEqual(result.status_code, 201)
        call = self.sdk.return_value.put_object.call_args.kwargs
        self.assertEqual(call["Key"], result.json["key"])
        self.assertEqual(json.loads(call["Body"]), data)

    def test_invalid_category(self):
        for bucket in ("", "jblabs-mock"):
            os.environ["S3_BUCKET"] = bucket
            for value in ("", "other", "Work", " ", ["work", "other"], ["work", "personal"]):
                result = self.client.post("/notes", data={**self.note, "category": value})
                self.assertEqual(result.status_code, 400)
        self.sdk.assert_not_called()
        self.assertFalse(self.directory.exists())

    def test_routes(self):
        for bucket in ("", "jblabs-mock"):
            os.environ["S3_BUCKET"] = bucket
            health = self.client.get("/health")
            self.assertEqual((health.status_code, health.json), (200, {"status": "ok"}))
            self.assertIn(b'action="notes"', self.client.get("/").data)
            for field in self.note:
                invalid = {**self.note, field: "  "}
                self.assertEqual(self.client.post("/notes", data=invalid).status_code, 400)
        self.sdk.assert_not_called()
        self.assertFalse(self.directory.exists())
