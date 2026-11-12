import os
import json
import threading
from typing import Dict, List, Optional, Any

BASE_DIR = os.path.dirname(os.path.abspath(__file__))
DEFAULT_DB_DIR = os.path.join(BASE_DIR, "db")
DEFAULT_OUT_DIR = os.path.join(BASE_DIR, "out")


class Storage:
    def __init__(self, db_dir: str = DEFAULT_DB_DIR, out_dir: str = DEFAULT_OUT_DIR):
        self.db_dir = db_dir
        self.out_dir = out_dir
        self._lock = threading.RLock()
        self._ensure_directories()

        self.users_file = os.path.join(self.db_dir, "users.json")
        self.teams_file = os.path.join(self.db_dir, "teams.json")
        self.boards_file = os.path.join(self.db_dir, "boards.json")
        self.tasks_file = os.path.join(self.db_dir, "tasks.json")

    def _ensure_directories(self):
        os.makedirs(self.db_dir, exist_ok=True)
        os.makedirs(self.out_dir, exist_ok=True)

    def _read_json(self, file_path: str) -> Dict[str, Any]:
        with self._lock:
            if not os.path.exists(file_path):
                return {}
            try:
                with open(file_path, "r", encoding="utf-8") as f:
                    content = f.read().strip()
                    if not content:
                        return {}
                    return json.loads(content)
            except (json.JSONDecodeError, OSError):
                return {}

    def _write_json(self, file_path: str, data: Dict[str, Any]):
        with self._lock:
            self._ensure_directories()
            temp_file = f"{file_path}.tmp"
            with open(temp_file, "w", encoding="utf-8") as f:
                json.dump(data, f, indent=2, ensure_ascii=False)
            os.replace(temp_file, file_path)

    def get_users(self) -> Dict[str, Any]:
        return self._read_json(self.users_file)

    def get_user(self, user_id: str) -> Optional[Dict[str, Any]]:
        users = self.get_users()
        return users.get(str(user_id))

    def save_user(self, user: Dict[str, Any]):
        with self._lock:
            users = self.get_users()
            users[str(user["id"])] = user
            self._write_json(self.users_file, users)

    def find_user_by_name(self, name: str) -> Optional[Dict[str, Any]]:
        users = self.get_users()
        for user in users.values():
            if user.get("name") == name:
                return user
        return None

    def get_teams(self) -> Dict[str, Any]:
        return self._read_json(self.teams_file)

    def get_team(self, team_id: str) -> Optional[Dict[str, Any]]:
        teams = self.get_teams()
        return teams.get(str(team_id))

    def save_team(self, team: Dict[str, Any]):
        with self._lock:
            teams = self.get_teams()
            teams[str(team["id"])] = team
            self._write_json(self.teams_file, teams)

    def find_team_by_name(self, name: str) -> Optional[Dict[str, Any]]:
        teams = self.get_teams()
        for team in teams.values():
            if team.get("name") == name:
                return team
        return None

    def get_boards(self) -> Dict[str, Any]:
        return self._read_json(self.boards_file)

    def get_board(self, board_id: str) -> Optional[Dict[str, Any]]:
        boards = self.get_boards()
        return boards.get(str(board_id))

    def save_board(self, board: Dict[str, Any]):
        with self._lock:
            boards = self.get_boards()
            boards[str(board["id"])] = board
            self._write_json(self.boards_file, boards)

    def find_board_by_name_and_team(self, name: str, team_id: str) -> Optional[Dict[str, Any]]:
        boards = self.get_boards()
        for board in boards.values():
            if board.get("name") == name and str(board.get("team_id")) == str(team_id):
                return board
        return None

    def get_tasks(self) -> Dict[str, Any]:
        return self._read_json(self.tasks_file)

    def get_task(self, task_id: str) -> Optional[Dict[str, Any]]:
        tasks = self.get_tasks()
        return tasks.get(str(task_id))

    def save_task(self, task: Dict[str, Any]):
        with self._lock:
            tasks = self.get_tasks()
            tasks[str(task["id"])] = task
            self._write_json(self.tasks_file, tasks)

    def list_tasks_by_board(self, board_id: str) -> List[Dict[str, Any]]:
        tasks = self.get_tasks()
        return [t for t in tasks.values() if str(t.get("board_id")) == str(board_id)]

    def find_task_by_title_and_board(self, title: str, board_id: str) -> Optional[Dict[str, Any]]:
        tasks = self.get_tasks()
        for task in tasks.values():
            if task.get("title") == title and str(task.get("board_id")) == str(board_id):
                return task
        return None

    def clear_all(self):
        with self._lock:
            for path in [self.users_file, self.teams_file, self.boards_file, self.tasks_file]:
                if os.path.exists(path):
                    try:
                        os.remove(path)
                    except OSError:
                        pass


storage_instance = Storage()
