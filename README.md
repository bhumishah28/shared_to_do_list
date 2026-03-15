# Shared To-Do List

A collaborative task management web app built with **Flask** and **SQLite**. Users can create personal and shared to-do lists, invite teammates by username, and track tasks together in real time.

---

## Features

- **User authentication** — Sign up, log in, and log out securely (passwords hashed with Werkzeug)
- **Personal lists** — Create, view, and delete your own to-do lists
- **Shared lists** — Invite any user to collaborate on a list by their username
- **Task management** — Add tasks, mark them done/undone, and delete them
- **Access control** — Only list owners can share or delete a list; contributors can add/edit tasks
- **Flash messages** — Real-time feedback for every action (success, warning, error)
- **Responsive UI** — Clean, modern design that works on desktop and mobile

---

## Tech Stack

| Layer     | Technology                     |
|-----------|-------------------------------|
| Backend   | Python 3 · Flask               |
| Database  | SQLite via Flask-SQLAlchemy    |
| Auth      | Werkzeug password hashing      |
| Frontend  | Custom CSS · Google Fonts      |

---

## Project Structure

```
shared_to_do_list/
├── app.py              # Flask routes and application entry point
├── models.py           # SQLAlchemy models (User, TodoList, Task, SharedAccess)
├── database.py         # SQLAlchemy db instance
├── requirements.txt    # Python dependencies
├── styles/
│   └── style.css       # Custom responsive stylesheet
└── templates/
    ├── base.html       # Base layout with navbar and flash messages
    ├── login.html      # Login page
    ├── signup.html     # Signup page
    ├── dashboard.html  # User dashboard (my lists + shared lists)
    └── list.html       # List detail page (tasks, share panel)
```

---

## Getting Started

### Prerequisites

- Python 3.8+
- `pip` and optionally `venv`

### Setup

```bash
# 1. Clone the repository
git clone https://github.com/<your-username>/shared_to_do_list.git
cd shared_to_do_list

# 2. Create and activate a virtual environment
python -m venv venv
# Windows
venv\Scripts\activate
# macOS/Linux
source venv/bin/activate

# 3. Install dependencies
pip install -r requirements.txt

# 4. run the app
python app.py
```

Open [http://127.0.0.1:5000](http://127.0.0.1:5000) in your browser.

> The SQLite database (`instance/todo.db`) is created automatically on first run.

---

## Environment Variables

| Variable     | Default                    | Description                          |
|--------------|----------------------------|--------------------------------------|
| `SECRET_KEY` | `dev-secret-change-me`     | Session signing key — **change this in production** |

Set it in your shell or a `.env` file before running in production:

```bash
export SECRET_KEY="your-strong-random-secret"
```

---

## Security Notes

- All forms use POST to mutate state (no GET-based toggles/deletes)
- Access to every list/task route is gated by both authentication and ownership checks
- Duplicate share entries are blocked at both the application and database level
- Passwords are hashed using PBKDF2-SHA256 (Werkzeug default)

---

## License

MIT — see [LICENSE](LICENSE) for details.
