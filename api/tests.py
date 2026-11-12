import os
import json
from django.test import TestCase, Client
from storage import storage_instance


class DjangoApiIntegrationTest(TestCase):

    def setUp(self):
        storage_instance.clear_all()
        self.client = Client()

    def tearDown(self):
        storage_instance.clear_all()

    def test_full_api_flow(self):
        user_res = self.client.post(
            "/api/users/",
            data=json.dumps({"name": "dj_user", "display_name": "Django User"}),
            content_type="application/json",
        )
        self.assertEqual(user_res.status_code, 201)
        user_id = user_res.json()["id"]

        desc_res = self.client.get(f"/api/users/{user_id}/")
        self.assertEqual(desc_res.status_code, 200)
        self.assertEqual(desc_res.json()["name"], "dj_user")

        team_res = self.client.post(
            "/api/teams/",
            data=json.dumps({
                "name": "Alpha Team",
                "description": "Django Alpha Squad",
                "admin": user_id
            }),
            content_type="application/json",
        )
        self.assertEqual(team_res.status_code, 201)
        team_id = team_res.json()["id"]

        board_res = self.client.post(
            "/api/boards/",
            data=json.dumps({
                "name": "Milestone 1",
                "description": "Initial Release",
                "team_id": team_id
            }),
            content_type="application/json",
        )
        self.assertEqual(board_res.status_code, 201)
        board_id = board_res.json()["id"]

        task_res = self.client.post(
            f"/api/boards/{board_id}/tasks/",
            data=json.dumps({
                "title": "Setup Pipeline",
                "description": "CI/CD setup",
                "user_id": user_id
            }),
            content_type="application/json",
        )
        self.assertEqual(task_res.status_code, 201)
        task_id = task_res.json()["id"]

        close_fail_res = self.client.post(f"/api/boards/{board_id}/close/")
        self.assertEqual(close_fail_res.status_code, 400)

        status_res = self.client.post(
            f"/api/tasks/{task_id}/status/",
            data=json.dumps({"status": "COMPLETE"}),
            content_type="application/json",
        )
        self.assertEqual(status_res.status_code, 200)

        close_ok_res = self.client.post(f"/api/boards/{board_id}/close/")
        self.assertEqual(close_ok_res.status_code, 200)

        export_res = self.client.get(f"/api/boards/{board_id}/export/")
        self.assertEqual(export_res.status_code, 200)
        self.assertIn("out_file", export_res.json())
