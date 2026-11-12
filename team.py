import json
import uuid
from datetime import datetime
from team_base import TeamBase
from storage import storage_instance, Storage
from exceptions import (
    ValidationError,
    EntityNotFoundError,
    DuplicateEntityError,
    BusinessRuleViolationError,
)


class Team(TeamBase):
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

    def create_team(self, request: str) -> str:
        data = self._parse_json(request)

        name = data.get("name")
        description = data.get("description", "")
        admin = data.get("admin")

        if not name or not isinstance(name, str):
            raise ValidationError("'name' is required and must be a non-empty string")
        if len(name) > 64:
            raise ValidationError("'name' cannot exceed 64 characters")

        if description is None:
            description = ""
        if not isinstance(description, str) or len(description) > 128:
            raise ValidationError("'description' cannot exceed 128 characters")

        if not admin or not isinstance(admin, str):
            raise ValidationError("'admin' user ID is required")

        if not self.storage.get_user(str(admin)):
            raise EntityNotFoundError(f"Admin user with id '{admin}' not found")

        if self.storage.find_team_by_name(name):
            raise DuplicateEntityError(f"Team with name '{name}' already exists")

        team_id = str(uuid.uuid4())
        creation_time = datetime.now().strftime("%Y-%m-%d %H:%M:%S")

        team_record = {
            "id": team_id,
            "name": name,
            "description": description,
            "creation_time": creation_time,
            "admin": str(admin),
            "users": [str(admin)],
        }

        self.storage.save_team(team_record)
        return json.dumps({"id": team_id})

    def list_teams(self) -> str:
        teams = self.storage.get_teams()
        result = [
            {
                "name": t["name"],
                "description": t.get("description", ""),
                "creation_time": t["creation_time"],
                "admin": t["admin"],
            }
            for t in teams.values()
        ]
        return json.dumps(result)

    def describe_team(self, request: str) -> str:
        data = self._parse_json(request)
        team_id = data.get("id")

        if not team_id:
            raise ValidationError("'id' is required")

        team = self.storage.get_team(str(team_id))
        if not team:
            raise EntityNotFoundError(f"Team with id '{team_id}' not found")

        result = {
            "name": team["name"],
            "description": team.get("description", ""),
            "creation_time": team["creation_time"],
            "admin": team["admin"],
        }
        return json.dumps(result)

    def update_team(self, request: str) -> str:
        data = self._parse_json(request)
        team_id = data.get("id")
        team_patch = data.get("team")

        if not team_id:
            raise ValidationError("'id' is required")
        if not isinstance(team_patch, dict):
            raise ValidationError("'team' object is required")

        team = self.storage.get_team(str(team_id))
        if not team:
            raise EntityNotFoundError(f"Team with id '{team_id}' not found")

        new_name = team_patch.get("name")
        if new_name is not None:
            if not isinstance(new_name, str) or len(new_name) > 64:
                raise ValidationError("'name' can be max 64 characters")
            existing_team = self.storage.find_team_by_name(new_name)
            if existing_team and str(existing_team["id"]) != str(team_id):
                raise DuplicateEntityError(f"Team with name '{new_name}' already exists")
            team["name"] = new_name

        new_description = team_patch.get("description")
        if new_description is not None:
            if not isinstance(new_description, str) or len(new_description) > 128:
                raise ValidationError("'description' can be max 128 characters")
            team["description"] = new_description

        new_admin = team_patch.get("admin")
        if new_admin is not None:
            if not isinstance(new_admin, str):
                raise ValidationError("'admin' must be a user ID string")
            if not self.storage.get_user(str(new_admin)):
                raise EntityNotFoundError(f"User with id '{new_admin}' not found")
            team["admin"] = str(new_admin)
            if str(new_admin) not in team.get("users", []):
                team["users"].append(str(new_admin))

        self.storage.save_team(team)
        return json.dumps({"status": "success"})

    def add_users_to_team(self, request: str):
        data = self._parse_json(request)
        team_id = data.get("id")
        users_to_add = data.get("users")

        if not team_id:
            raise ValidationError("'id' is required")
        if not isinstance(users_to_add, list):
            raise ValidationError("'users' must be a list of user IDs")

        if len(users_to_add) > 50:
            raise BusinessRuleViolationError("Cannot add more than 50 users at a time")

        team = self.storage.get_team(str(team_id))
        if not team:
            raise EntityNotFoundError(f"Team with id '{team_id}' not found")

        current_users = set(team.get("users", []))

        for uid in users_to_add:
            if not self.storage.get_user(str(uid)):
                raise EntityNotFoundError(f"User with id '{uid}' not found")

        new_user_set = current_users.union({str(u) for u in users_to_add})
        if len(new_user_set) > 50:
            raise BusinessRuleViolationError(
                f"Team user capacity exceeded. Max 50 users allowed (current: {len(current_users)}, trying to reach: {len(new_user_set)})"
            )

        team["users"] = list(new_user_set)
        self.storage.save_team(team)
        return json.dumps({"status": "success"})

    def remove_users_from_team(self, request: str):
        data = self._parse_json(request)
        team_id = data.get("id")
        users_to_remove = data.get("users")

        if not team_id:
            raise ValidationError("'id' is required")
        if not isinstance(users_to_remove, list):
            raise ValidationError("'users' must be a list of user IDs")

        team = self.storage.get_team(str(team_id))
        if not team:
            raise EntityNotFoundError(f"Team with id '{team_id}' not found")

        current_users = team.get("users", [])
        remove_set = {str(u) for u in users_to_remove}
        team["users"] = [u for u in current_users if u not in remove_set]

        self.storage.save_team(team)
        return json.dumps({"status": "success"})

    def list_team_users(self, request: str):
        data = self._parse_json(request)
        team_id = data.get("id")

        if not team_id:
            raise ValidationError("'id' is required")

        team = self.storage.get_team(str(team_id))
        if not team:
            raise EntityNotFoundError(f"Team with id '{team_id}' not found")

        user_ids = team.get("users", [])
        result = []
        for uid in user_ids:
            user = self.storage.get_user(str(uid))
            if user:
                result.append({
                    "id": user["id"],
                    "name": user["name"],
                    "display_name": user.get("display_name", ""),
                })

        return json.dumps(result)
