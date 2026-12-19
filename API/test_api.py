from pathlib import Path
import tempfile
import unittest

from fastapi.testclient import TestClient

import main


class ApiTestCase(unittest.TestCase):
    def setUp(self):
        self.temp_dir = tempfile.TemporaryDirectory()
        main.DB_PATH = Path(self.temp_dir.name) / "test.db"
        main.init_db()
        self.client = TestClient(main.app)

    def tearDown(self):
        self.temp_dir.cleanup()

    def test_crud_and_summary(self):
        response = self.client.post("/tasks", json={
            "week": 1,
            "title": "First task",
            "status": "done",
            "score": 90,
        })
        self.assertEqual(response.status_code, 201)
        task = response.json()
        self.assertEqual(task["id"], 1)
        self.assertEqual(task["score"], 90)

        self.assertEqual(self.client.get("/tasks/1").json()["title"], "First task")
        self.assertEqual(len(self.client.get("/tasks", params={"week": 1}).json()), 1)
        self.assertEqual(len(self.client.get("/tasks", params={"status": "pending"}).json()), 0)

        response = self.client.patch("/tasks/1", json={"status": "in_progress", "notes": "review"})
        self.assertEqual(response.status_code, 200)
        self.assertEqual(response.json()["status"], "in_progress")

        self.client.post("/tasks", json={"week": 2, "title": "Second task"})
        summary = self.client.get("/tasks/summary").json()
        self.assertEqual(summary["total"], 2)
        self.assertEqual(summary["by_status"], {"pending": 1, "in_progress": 1, "done": 0})
        self.assertEqual(summary["average_score"], 90)

        self.assertEqual(self.client.delete("/tasks/1").status_code, 204)
        self.assertEqual(self.client.get("/tasks/1").status_code, 404)

    def test_validation_and_missing(self):
        self.assertEqual(self.client.post("/tasks", json={"week": 0, "title": "bad"}).status_code, 422)
        self.assertEqual(self.client.post("/tasks", json={"week": 1, "title": ""}).status_code, 422)
        self.assertEqual(self.client.get("/tasks/999").status_code, 404)
        self.assertEqual(self.client.delete("/tasks/999").status_code, 404)


if __name__ == "__main__":
    unittest.main()
