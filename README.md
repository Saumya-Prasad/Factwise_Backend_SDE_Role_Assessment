# Factwise Team Project Planner

A robust, modular, and high-performance Team Project Planner backend tool built in Python and Django. The tool implements user management, team management, project boards, and task tracking adhering strictly to the abstract interfaces, domain constraints, and persistence requirements.

---

## Architecture & Design Choices

The application is structured into clear layers with strict separation of concerns:

```
factwise-python/
├── db/                       # Local file storage for persistence (auto-created)
├── out/                      # Exported board txt reports (auto-created)
├── user_base.py              # UserBase abstract interface
├── team_base.py              # TeamBase abstract interface
├── project_board_base.py     # ProjectBoardBase abstract interface
├── user.py                   # Concrete implementation of UserBase
├── team.py                   # Concrete implementation of TeamBase
├── project_board.py          # Concrete implementation of ProjectBoardBase
├── storage.py                # Thread-safe JSON file persistence engine
├── exceptions.py             # Custom domain exception hierarchy
├── projectplanner/           # Django project configuration (settings, urls, wsgi)
├── api/                      # Django REST API app (views, endpoints, test suite)
├── tests.py                  # Standalone unittest suite for base classes
├── manage.py                 # Django command-line runner
├── requirements.txt          # Python dependencies
└── README.md                 # Project documentation
```

### 1. Dual Interface Design
- **Programmatic API**: The concrete classes (`User`, `Team`, `ProjectBoard`) directly extend `UserBase`, `TeamBase`, and `ProjectBoardBase`. They accept and return JSON strings, making them directly callable by automated grading scripts, test frameworks, or other Python modules.
- **REST Web API**: Built with **Django**, exposing standard HTTP endpoints (`/api/users/`, `/api/teams/`, `/api/boards/`, `/api/tasks/`) that wrap the concrete classes and return proper HTTP status codes (`200`, `201`, `400`, `404`, `409`).

### 2. Persistence Layer (`storage.py`)
- Per the problem statement, all persistence is handled via local file storage in the `db/` directory.
- Structured into atomic JSON files (`users.json`, `teams.json`, `boards.json`, `tasks.json`).
- Uses thread-safe re-entrant locks (`threading.RLock`) and atomic write-replace operations to prevent race conditions or file corruption during concurrent operations.
- The storage implementation is completely encapsulated: consumers of the API never interact directly with files.

### 3. Creative Board Export (`out/`)
- Generates a structured ASCII board summary in `out/board_<board_id>.txt`.
- Includes board metadata, timeline, summary statistics, and organized task lists categorized by status (`OPEN`, `IN_PROGRESS`, `COMPLETE`) with assignee details.

---

## Assumptions & Rationale

1. **`add_task` Target Board**:
   - The docstring defines constraints: *"task title must be unique for a board"* and *"Can only add task to an OPEN board"*.
   - To associate a task with its board, the request accepts `board_id` (or `id`) in the payload. In the Django REST endpoint, this is passed via URL path (`/api/boards/<board_id>/tasks/`).
2. **`describe_user` Description Field**:
   - The `create_user` method takes `name` and `display_name`, while `describe_user` outputs `name`, `description`, and `creation_time`. `display_name` is returned as `description` to match the exact schema.
3. **Team Size Cap**:
   - The constraint *"Cap the max users that can be added to 50"* is enforced on both the request batch size and the cumulative team membership (total members cannot exceed 50).
4. **Board Closure Pre-requisite**:
   - A board cannot be closed unless all associated tasks are in `COMPLETE` status. An exception is raised if any task is `OPEN` or `IN_PROGRESS`.
5. **User Name Immutability**:
   - As constrained, updating a user with a different `name` raises a domain exception.

---

## Setup & Installation

### Requirements
- Python 3.10+
- Django 4.2+

### Installation
```bash
pip install -r requirements.txt
```

---

## Running the Application

### 1. Standalone Python Usage
Import and use the concrete classes directly:
```python
from user import User
from team import Team
from project_board import ProjectBoard

user_service = User()
user_resp = user_service.create_user('{"name": "alice", "display_name": "Alice Smith"}')
print(user_resp)  # {"id": "<user_id>"}
```

### 2. Running Django Server
Start the development server:
```bash
python manage.py runserver
```
Endpoints are hosted under `/api/`:
- `GET /api/users/` / `POST /api/users/`
- `GET /api/users/<user_id>/` / `PUT /api/users/<user_id>/`
- `GET /api/users/<user_id>/teams/`
- `GET /api/teams/` / `POST /api/teams/`
- `GET /api/teams/<team_id>/` / `PUT /api/teams/<team_id>/`
- `GET /api/teams/<team_id>/users/` / `POST /api/teams/<team_id>/users/` / `DELETE /api/teams/<team_id>/users/`
- `GET /api/teams/<team_id>/boards/`
- `POST /api/boards/`
- `POST /api/boards/<board_id>/close/`
- `POST /api/boards/<board_id>/tasks/`
- `POST /api/tasks/<task_id>/status/`
- `GET /api/boards/<board_id>/export/`

---

## Running Tests

### 1. Django Integration Test Suite
```bash
python manage.py test
```

### 2. Standalone Unit Tests
```bash
python -m unittest tests.py
```
Both test suites test all 18 methods, constraints, edge cases, exceptions, and file persistence.

