import os
import json
import uuid
from datetime import datetime
from project_board_base import ProjectBoardBase
from storage import storage_instance, Storage
from exceptions import (
    ValidationError,
    EntityNotFoundError,
    DuplicateEntityError,
    BusinessRuleViolationError,
)

VALID_TASK_STATUSES = {"OPEN", "IN_PROGRESS", "COMPLETE"}


class ProjectBoard(ProjectBoardBase):
    def __init__(self, storage: Storage = None):
        self.storage = storage or storage_instance

    def _parse_json(self, request: str) -> dict:
        if not isinstance(request, str):
            raise ValidationError("Request must be a JSON string")
        try:
            data = json.loads(request)
            if not isinstance(data, dict):
                raise ValidationError("Request JSON must be an object")
            return data
        except json.JSONDecodeError as e:
            raise ValidationError(f"Invalid JSON string: {str(e)}")

    def create_board(self, request: str) -> str:
        data = self._parse_json(request)

        name = data.get("name")
        description = data.get("description", "")
        team_id = data.get("team_id")
        creation_time = data.get("creation_time") or datetime.now().strftime("%Y-%m-%d %H:%M:%S")

        if not name or not isinstance(name, str):
            raise ValidationError("'name' is required and must be a non-empty string")
        if len(name) > 64:
            raise ValidationError("'name' cannot exceed 64 characters")

        if description is None:
            description = ""
        if not isinstance(description, str) or len(description) > 128:
            raise ValidationError("'description' cannot exceed 128 characters")

        if not team_id or not isinstance(team_id, str):
            raise ValidationError("'team_id' is required")

        if not self.storage.get_team(str(team_id)):
            raise EntityNotFoundError(f"Team with id '{team_id}' not found")

        if self.storage.find_board_by_name_and_team(name, team_id):
            raise DuplicateEntityError(f"Board with name '{name}' already exists for team '{team_id}'")

        board_id = str(uuid.uuid4())

        board_record = {
            "id": board_id,
            "name": name,
            "description": description,
            "team_id": str(team_id),
            "creation_time": creation_time,
            "status": "OPEN",
            "end_time": None,
        }

        self.storage.save_board(board_record)
        return json.dumps({"id": board_id})

    def close_board(self, request: str) -> str:
        data = self._parse_json(request)
        board_id = data.get("id")

        if not board_id:
            raise ValidationError("'id' is required")

        board = self.storage.get_board(str(board_id))
        if not board:
            raise EntityNotFoundError(f"Board with id '{board_id}' not found")

        if board.get("status") == "CLOSED":
            raise BusinessRuleViolationError("Board is already closed")

        tasks = self.storage.list_tasks_by_board(str(board_id))
        incomplete_tasks = [t for t in tasks if t.get("status") != "COMPLETE"]

        if incomplete_tasks:
            raise BusinessRuleViolationError(
                f"Cannot close board: {len(incomplete_tasks)} task(s) are not COMPLETE"
            )

        board["status"] = "CLOSED"
        board["end_time"] = datetime.now().strftime("%Y-%m-%d %H:%M:%S")
        self.storage.save_board(board)

        return json.dumps({"status": "success"})

    def add_task(self, request: str) -> str:
        data = self._parse_json(request)

        title = data.get("title")
        description = data.get("description", "")
        user_id = data.get("user_id")
        creation_time = data.get("creation_time") or datetime.now().strftime("%Y-%m-%d %H:%M:%S")
        board_id = data.get("board_id") or data.get("id")

        if not board_id:
            raise ValidationError("'board_id' is required to add a task")

        board = self.storage.get_board(str(board_id))
        if not board:
            raise EntityNotFoundError(f"Board with id '{board_id}' not found")

        if board.get("status") != "OPEN":
            raise BusinessRuleViolationError("Can only add task to an OPEN board")

        if not title or not isinstance(title, str):
            raise ValidationError("'title' is required and must be a non-empty string")
        if len(title) > 64:
            raise ValidationError("'title' cannot exceed 64 characters")

        if description is None:
            description = ""
        if not isinstance(description, str) or len(description) > 128:
            raise ValidationError("'description' cannot exceed 128 characters")

        if not user_id or not isinstance(user_id, str):
            raise ValidationError("'user_id' is required")

        if not self.storage.get_user(str(user_id)):
            raise EntityNotFoundError(f"User with id '{user_id}' not found")

        if self.storage.find_task_by_title_and_board(title, board_id):
            raise DuplicateEntityError(f"Task with title '{title}' already exists for board '{board_id}'")

        task_id = str(uuid.uuid4())

        task_record = {
            "id": task_id,
            "title": title,
            "description": description,
            "user_id": str(user_id),
            "board_id": str(board_id),
            "creation_time": creation_time,
            "status": "OPEN",
        }

        self.storage.save_task(task_record)
        return json.dumps({"id": task_id})

    def update_task_status(self, request: str):
        data = self._parse_json(request)
        task_id = data.get("id")
        status = data.get("status")

        if not task_id:
            raise ValidationError("'id' is required")
        if not status or status not in VALID_TASK_STATUSES:
            raise ValidationError(f"'status' must be one of: {', '.join(sorted(VALID_TASK_STATUSES))}")

        task = self.storage.get_task(str(task_id))
        if not task:
            raise EntityNotFoundError(f"Task with id '{task_id}' not found")

        task["status"] = status
        self.storage.save_task(task)
        return json.dumps({"status": "success"})

    def list_boards(self, request: str) -> str:
        data = self._parse_json(request)
        team_id = data.get("id")

        if not team_id:
            raise ValidationError("'id' is required")

        team = self.storage.get_team(str(team_id))
        if not team:
            raise EntityNotFoundError(f"Team with id '{team_id}' not found")

        boards = self.storage.get_boards()
        team_id_str = str(team_id)
        open_boards = [
            {"id": b["id"], "name": b["name"]}
            for b in boards.values()
            if str(b.get("team_id")) == team_id_str and b.get("status") == "OPEN"
        ]

        return json.dumps(open_boards)

    def export_board(self, request: str) -> str:
        data = self._parse_json(request)
        board_id = data.get("id")

        if not board_id:
            raise ValidationError("'id' is required")

        board = self.storage.get_board(str(board_id))
        if not board:
            raise EntityNotFoundError(f"Board with id '{board_id}' not found")

        team = self.storage.get_team(str(board.get("team_id", "")))
        team_name = team["name"] if team else "Unknown"

        tasks = self.storage.list_tasks_by_board(str(board_id))

        total_tasks = len(tasks)
        completed_tasks = [t for t in tasks if t.get("status") == "COMPLETE"]
        in_progress_tasks = [t for t in tasks if t.get("status") == "IN_PROGRESS"]
        open_tasks = [t for t in tasks if t.get("status") == "OPEN"]

        lines = [
            "=" * 80,
            f" PROJECT BOARD REPORT: {board['name'].upper()}",
            "=" * 80,
            f" Board ID      : {board['id']}",
            f" Team Name     : {team_name} (ID: {board.get('team_id')})",
            f" Status        : {board.get('status')}",
            f" Description   : {board.get('description') or 'N/A'}",
            f" Created At    : {board.get('creation_time')}",
            f" Closed At     : {board.get('end_time') or 'Active (In Progress)'}",
            "-" * 80,
            " SUMMARY STATISTICS",
            f" Total Tasks   : {total_tasks}",
            f" Completed     : {len(completed_tasks)}",
            f" In Progress   : {len(in_progress_tasks)}",
            f" Open          : {len(open_tasks)}",
            "=" * 80,
            "",
        ]

        def format_tasks(task_list, status_heading):
            section = [f"--- {status_heading} ({len(task_list)}) ---"]
            if not task_list:
                section.append("  (No tasks in this section)")
            else:
                for idx, t in enumerate(task_list, 1):
                    user = self.storage.get_user(str(t.get("user_id", "")))
                    user_display = (
                        f"{user['name']} ({user.get('display_name')})"
                        if user
                        else f"User ID: {t.get('user_id')}"
                    )
                    section.append(f"  {idx}. [{t.get('status')}] {t['title']}")
                    section.append(f"     Task ID     : {t['id']}")
                    section.append(f"     Assignee    : {user_display}")
                    section.append(f"     Created At  : {t.get('creation_time')}")
                    section.append(f"     Description : {t.get('description') or 'N/A'}")
                    section.append("")
            return section

        lines.extend(format_tasks(open_tasks, "OPEN TASKS"))
        lines.append("")
        lines.extend(format_tasks(in_progress_tasks, "IN PROGRESS TASKS"))
        lines.append("")
        lines.extend(format_tasks(completed_tasks, "COMPLETED TASKS"))
        lines.append("")
        lines.append("=" * 80)
        lines.append(" End of Board Report")
        lines.append("=" * 80)

        filename = f"board_{board_id}.txt"
        file_path = os.path.join(self.storage.out_dir, filename)

        with open(file_path, "w", encoding="utf-8") as f:
            f.write("\n".join(lines))

        return json.dumps({"out_file": filename})
