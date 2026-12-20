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
        self.body = json.dumps(self.note, ensure_ascii=False, indent=2).encode("utf-8")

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
