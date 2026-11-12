import json
import uuid
from datetime import datetime
from user_base import UserBase
from storage import storage_instance, Storage
from exceptions import (
    ValidationError,
    EntityNotFoundError,
    DuplicateEntityError,
    BusinessRuleViolationError,
)


class User(UserBase):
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

    def create_user(self, request: str) -> str:
        data = self._parse_json(request)

        name = data.get("name")
        display_name = data.get("display_name")

        if not name or not isinstance(name, str):
            raise ValidationError("'name' is required and must be a non-empty string")
        if not display_name or not isinstance(display_name, str):
            raise ValidationError("'display_name' is required and must be a non-empty string")

        if len(name) > 64:
            raise ValidationError("'name' cannot exceed 64 characters")
        if len(display_name) > 64:
            raise ValidationError("'display_name' cannot exceed 64 characters")

        if self.storage.find_user_by_name(name):
            raise DuplicateEntityError(f"User with name '{name}' already exists")

        user_id = str(uuid.uuid4())
        creation_time = datetime.now().strftime("%Y-%m-%d %H:%M:%S")

        user_record = {
            "id": user_id,
            "name": name,
            "display_name": display_name,
            "creation_time": creation_time,
        }

        self.storage.save_user(user_record)
        return json.dumps({"id": user_id})

    def list_users(self) -> str:
        users = self.storage.get_users()
        result = [
            {
                "name": u["name"],
                "display_name": u["display_name"],
                "creation_time": u["creation_time"],
            }
            for u in users.values()
        ]
        return json.dumps(result)

    def describe_user(self, request: str) -> str:
        data = self._parse_json(request)
        user_id = data.get("id")

        if not user_id:
            raise ValidationError("'id' is required")

        user = self.storage.get_user(str(user_id))
        if not user:
            raise EntityNotFoundError(f"User with id '{user_id}' not found")

        result = {
            "name": user["name"],
            "description": user.get("display_name", ""),
            "creation_time": user["creation_time"],
        }
        return json.dumps(result)

    def update_user(self, request: str) -> str:
        data = self._parse_json(request)
        user_id = data.get("id")
        user_patch = data.get("user")

        if not user_id:
            raise ValidationError("'id' is required")
        if not isinstance(user_patch, dict):
            raise ValidationError("'user' object is required")

        user = self.storage.get_user(str(user_id))
        if not user:
            raise EntityNotFoundError(f"User with id '{user_id}' not found")

        new_name = user_patch.get("name")
        if new_name is not None:
            if not isinstance(new_name, str) or len(new_name) > 64:
                raise ValidationError("'name' can be max 64 characters")
            if new_name != user["name"]:
                raise BusinessRuleViolationError("User name cannot be updated")

        new_display_name = user_patch.get("display_name")
        if new_display_name is not None:
            if not isinstance(new_display_name, str) or len(new_display_name) > 128:
                raise ValidationError("'display_name' can be max 128 characters")
            user["display_name"] = new_display_name

        self.storage.save_user(user)
        return json.dumps({"status": "success"})

    def get_user_teams(self, request: str) -> str:
        data = self._parse_json(request)
        user_id = data.get("id")

        if not user_id:
            raise ValidationError("'id' is required")

        user = self.storage.get_user(str(user_id))
        if not user:
            raise EntityNotFoundError(f"User with id '{user_id}' not found")

        teams = self.storage.get_teams()
        user_id_str = str(user_id)
        matching_teams = []

        for team in teams.values():
            is_admin = str(team.get("admin")) == user_id_str
            is_member = user_id_str in [str(u) for u in team.get("users", [])]
            if is_admin or is_member:
                matching_teams.append({
                    "name": team["name"],
                    "description": team.get("description", ""),
                    "creation_time": team["creation_time"],
                })

        return json.dumps(matching_teams)
