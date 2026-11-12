import os
import shutil
import unittest
import json
from storage import Storage
from user import User
from team import Team
from project_board import ProjectBoard
from exceptions import (
    ValidationError,
    EntityNotFoundError,
    DuplicateEntityError,
    BusinessRuleViolationError,
)

TEST_DB_DIR = os.path.join(os.path.dirname(os.path.abspath(__file__)), "test_db")
TEST_OUT_DIR = os.path.join(os.path.dirname(os.path.abspath(__file__)), "test_out")


class TestProjectPlanner(unittest.TestCase):

    def setUp(self):
        if os.path.exists(TEST_DB_DIR):
            shutil.rmtree(TEST_DB_DIR)
        if os.path.exists(TEST_OUT_DIR):
            shutil.rmtree(TEST_OUT_DIR)
        self.storage = Storage(db_dir=TEST_DB_DIR, out_dir=TEST_OUT_DIR)
        self.user_service = User(storage=self.storage)
        self.team_service = Team(storage=self.storage)
        self.board_service = ProjectBoard(storage=self.storage)

    def tearDown(self):
        if os.path.exists(TEST_DB_DIR):
            shutil.rmtree(TEST_DB_DIR)
        if os.path.exists(TEST_OUT_DIR):
            shutil.rmtree(TEST_OUT_DIR)

    def test_create_user_success(self):
        req = json.dumps({"name": "alice", "display_name": "Alice Smith"})
        res = json.loads(self.user_service.create_user(req))
        self.assertIn("id", res)
        user_id = res["id"]

        desc_res = json.loads(self.user_service.describe_user(json.dumps({"id": user_id})))
        self.assertEqual(desc_res["name"], "alice")
        self.assertEqual(desc_res["description"], "Alice Smith")
        self.assertTrue(desc_res["creation_time"])

    def test_create_user_duplicate_name(self):
        req = json.dumps({"name": "alice", "display_name": "Alice 1"})
        self.user_service.create_user(req)
        with self.assertRaises(DuplicateEntityError):
            self.user_service.create_user(req)

    def test_create_user_length_constraints(self):
        long_name = "a" * 65
        with self.assertRaises(ValidationError):
            self.user_service.create_user(json.dumps({"name": long_name, "display_name": "Short"}))

        long_display = "b" * 65
        with self.assertRaises(ValidationError):
            self.user_service.create_user(json.dumps({"name": "valid", "display_name": long_display}))

    def test_list_users(self):
        self.user_service.create_user(json.dumps({"name": "u1", "display_name": "User 1"}))
        self.user_service.create_user(json.dumps({"name": "u2", "display_name": "User 2"}))
        users = json.loads(self.user_service.list_users())
        self.assertEqual(len(users), 2)
        names = [u["name"] for u in users]
        self.assertIn("u1", names)
        self.assertIn("u2", names)

    def test_update_user_immutable_name(self):
        res = json.loads(self.user_service.create_user(json.dumps({"name": "bob", "display_name": "Bob B"})))
        user_id = res["id"]

        req_invalid = json.dumps({"id": user_id, "user": {"name": "bobby", "display_name": "Bob Updated"}})
        with self.assertRaises(BusinessRuleViolationError):
            self.user_service.update_user(req_invalid)

        req_valid = json.dumps({"id": user_id, "user": {"name": "bob", "display_name": "Bob The Builder"}})
        self.user_service.update_user(req_valid)
        desc = json.loads(self.user_service.describe_user(json.dumps({"id": user_id})))
        self.assertEqual(desc["description"], "Bob The Builder")

    def test_create_team_success(self):
        u_res = json.loads(self.user_service.create_user(json.dumps({"name": "lead", "display_name": "Team Lead"})))
        admin_id = u_res["id"]

        t_res = json.loads(self.team_service.create_team(json.dumps({
            "name": "Backend Team",
            "description": "Handles APIs and databases",
            "admin": admin_id
        })))
        self.assertIn("id", t_res)
        team_id = t_res["id"]

        desc = json.loads(self.team_service.describe_team(json.dumps({"id": team_id})))
        self.assertEqual(desc["name"], "Backend Team")
        self.assertEqual(desc["admin"], admin_id)

    def test_create_team_invalid_admin(self):
        with self.assertRaises(EntityNotFoundError):
            self.team_service.create_team(json.dumps({
                "name": "Orphan Team",
                "description": "No admin",
                "admin": "non-existent-user-id"
            }))

    def test_team_user_management_and_cap(self):
        admin_res = json.loads(self.user_service.create_user(json.dumps({"name": "admin", "display_name": "Admin"})))
        team_res = json.loads(self.team_service.create_team(json.dumps({
            "name": "Scale Team",
            "description": "Team to test 50 cap",
            "admin": admin_res["id"]
        })))
        team_id = team_res["id"]

        user_ids = []
        for i in range(49):
            u = json.loads(self.user_service.create_user(json.dumps({"name": f"usr_{i}", "display_name": f"User {i}"})))
            user_ids.append(u["id"])

        self.team_service.add_users_to_team(json.dumps({"id": team_id, "users": user_ids}))

        members = json.loads(self.team_service.list_team_users(json.dumps({"id": team_id})))
        self.assertEqual(len(members), 50)

        u_extra = json.loads(self.user_service.create_user(json.dumps({"name": "extra", "display_name": "Extra"})))
        with self.assertRaises(BusinessRuleViolationError):
            self.team_service.add_users_to_team(json.dumps({"id": team_id, "users": [u_extra["id"]]}))

        user_teams = json.loads(self.user_service.get_user_teams(json.dumps({"id": user_ids[0]})))
        self.assertEqual(len(user_teams), 1)
        self.assertEqual(user_teams[0]["name"], "Scale Team")

        self.team_service.remove_users_from_team(json.dumps({"id": team_id, "users": [user_ids[0]]}))
        members_after = json.loads(self.team_service.list_team_users(json.dumps({"id": team_id})))
        self.assertEqual(len(members_after), 49)

    def test_board_lifecycle_and_constraints(self):
        u_res = json.loads(self.user_service.create_user(json.dumps({"name": "dev", "display_name": "Developer"})))
        user_id = u_res["id"]
        t_res = json.loads(self.team_service.create_team(json.dumps({
            "name": "Dev Team",
            "description": "Engineering team",
            "admin": user_id
        })))
        team_id = t_res["id"]

        b_res = json.loads(self.board_service.create_board(json.dumps({
            "name": "Sprint 1",
            "description": "First delivery cycle",
            "team_id": team_id
        })))
        board_id = b_res["id"]

        with self.assertRaises(DuplicateEntityError):
            self.board_service.create_board(json.dumps({
                "name": "Sprint 1",
                "description": "Duplicate sprint",
                "team_id": team_id
            }))

        boards = json.loads(self.board_service.list_boards(json.dumps({"id": team_id})))
        self.assertEqual(len(boards), 1)
        self.assertEqual(boards[0]["name"], "Sprint 1")

        task_res = json.loads(self.board_service.add_task(json.dumps({
            "board_id": board_id,
            "title": "Build Auth",
            "description": "JWT authentication module",
            "user_id": user_id
        })))
        task_id = task_res["id"]

        with self.assertRaises(DuplicateEntityError):
            self.board_service.add_task(json.dumps({
                "board_id": board_id,
                "title": "Build Auth",
                "description": "Another auth task",
                "user_id": user_id
            }))

        with self.assertRaises(BusinessRuleViolationError):
            self.board_service.close_board(json.dumps({"id": board_id}))

        self.board_service.update_task_status(json.dumps({"id": task_id, "status": "IN_PROGRESS"}))
        with self.assertRaises(BusinessRuleViolationError):
            self.board_service.close_board(json.dumps({"id": board_id}))

        self.board_service.update_task_status(json.dumps({"id": task_id, "status": "COMPLETE"}))
        self.board_service.close_board(json.dumps({"id": board_id}))

        open_boards = json.loads(self.board_service.list_boards(json.dumps({"id": team_id})))
        self.assertEqual(len(open_boards), 0)

        with self.assertRaises(BusinessRuleViolationError):
            self.board_service.add_task(json.dumps({
                "board_id": board_id,
                "title": "Post Close Task",
                "description": "Should fail",
                "user_id": user_id
            }))

        export_res = json.loads(self.board_service.export_board(json.dumps({"id": board_id})))
        out_filename = export_res["out_file"]
        export_file_path = os.path.join(TEST_OUT_DIR, out_filename)
        self.assertTrue(os.path.exists(export_file_path))

        with open(export_file_path, "r", encoding="utf-8") as f:
            content = f.read()
        self.assertIn("PROJECT BOARD REPORT: SPRINT 1", content)
        self.assertIn("Build Auth", content)
        self.assertIn("COMPLETED TASKS", content)

    def test_persistence_across_instances(self):
        u_res = json.loads(self.user_service.create_user(json.dumps({"name": "persisted", "display_name": "Persisted User"})))
        user_id = u_res["id"]

        new_storage = Storage(db_dir=TEST_DB_DIR, out_dir=TEST_OUT_DIR)
        new_user_service = User(storage=new_storage)

        desc = json.loads(new_user_service.describe_user(json.dumps({"id": user_id})))
        self.assertEqual(desc["name"], "persisted")
        self.assertEqual(desc["description"], "Persisted User")


if __name__ == "__main__":
    unittest.main()
