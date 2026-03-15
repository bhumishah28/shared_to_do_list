import os
from functools import wraps

from flask import Flask, flash, render_template, request, redirect, url_for, session
from database import db
from models import User, TodoList, Task, SharedAccess
from werkzeug.security import generate_password_hash, check_password_hash

app = Flask(__name__, static_folder="styles", static_url_path="/styles")
app.config['SECRET_KEY'] = os.environ.get("SECRET_KEY", "dev-secret-change-me")
app.config['SQLALCHEMY_DATABASE_URI'] = 'sqlite:///todo.db'
app.config['SQLALCHEMY_TRACK_MODIFICATIONS'] = False

db.init_app(app)


def login_required(view):
    @wraps(view)
    def wrapped_view(*args, **kwargs):
        if "user_id" not in session:
            flash("Please log in to continue.", "warning")
            return redirect(url_for("login"))
        return view(*args, **kwargs)

    return wrapped_view


def get_list_for_user(list_id, user_id):
    todo_list = db.session.get(TodoList, list_id)
    if not todo_list:
        return None, False

    is_owner = todo_list.owner_id == user_id
    has_shared_access = SharedAccess.query.filter_by(
        list_id=list_id,
        user_id=user_id
    ).first() is not None

    if not (is_owner or has_shared_access):
        return None, False

    return todo_list, is_owner

# Home route

@app.route("/")
def home():
    if "user_id" in session:
        return redirect(url_for("dashboard"))
    return redirect(url_for("login"))

# Signup route

@app.route("/signup", methods=["GET", "POST"])
def signup():
    if request.method == "POST":
        username = request.form.get("username", "").strip()
        password_raw = request.form.get("password", "")

        if len(username) < 3:
            flash("Username must be at least 3 characters.", "danger")
            return render_template("signup.html")

        if len(password_raw) < 6:
            flash("Password must be at least 6 characters.", "danger")
            return render_template("signup.html")

        if User.query.filter_by(username=username).first():
            flash("That username is already taken.", "danger")
            return render_template("signup.html")

        password = generate_password_hash(password_raw)

        user = User(username=username, password=password)

        db.session.add(user)
        db.session.commit()

        flash("Account created. Please log in.", "success")
        return redirect(url_for("login"))

    return render_template("signup.html")


# Login route

@app.route("/login", methods=["GET", "POST"])
def login():
    if request.method == "POST":
        username = request.form.get("username", "").strip()
        password = request.form.get("password", "")

        user = User.query.filter_by(username=username).first()

        if user and check_password_hash(user.password, password):
            session["user_id"] = user.id
            flash("Logged in successfully.", "success")
            return redirect(url_for("dashboard"))

        flash("Invalid username or password.", "danger")

    return render_template("login.html")


# Dashboard

@app.route("/dashboard")
@login_required
def dashboard():
    user_id = session["user_id"]
    current_user = db.session.get(User, user_id)

    if not current_user:
        session.pop("user_id", None)
        flash("Session expired. Please log in again.", "warning")
        return redirect(url_for("login"))

    owned_lists = TodoList.query.filter_by(owner_id=user_id).order_by(TodoList.id.desc()).all()

    shared_lists = db.session.query(TodoList)\
        .join(SharedAccess)\
        .filter(SharedAccess.user_id == user_id)\
        .order_by(TodoList.id.desc()).all()

    return render_template(
        "dashboard.html",
        owned_lists=owned_lists,
        shared_lists=shared_lists,
        current_user=current_user
    )


# Create new todo list

@app.route("/create_list", methods=["POST"])
@login_required
def create_list():
    title = request.form.get("title", "").strip()

    if len(title) < 2:
        flash("List name must be at least 2 characters.", "danger")
        return redirect(url_for("dashboard"))

    new_list = TodoList(
        title=title,
        owner_id=session["user_id"]
    )

    db.session.add(new_list)
    db.session.commit()

    flash("New list created.", "success")
    return redirect(url_for("dashboard"))


# View tasks inside a list

@app.route("/list/<int:list_id>")
@login_required
def view_list(list_id):
    todo_list, is_owner = get_list_for_user(list_id, session["user_id"])

    if not todo_list:
        flash("You do not have access to that list.", "danger")
        return redirect(url_for("dashboard"))

    tasks = Task.query.filter_by(list_id=list_id).order_by(Task.id.desc()).all()
    owner = db.session.get(User, todo_list.owner_id)

    return render_template(
        "list.html",
        todo_list=todo_list,
        tasks=tasks,
        list_id=list_id,
        is_owner=is_owner,
        owner_name=owner.username if owner else "Unknown"
    )


# Add task to list

@app.route("/add_task/<int:list_id>", methods=["POST"])
@login_required
def add_task(list_id):
    todo_list, _ = get_list_for_user(list_id, session["user_id"])
    if not todo_list:
        flash("You cannot add tasks to this list.", "danger")
        return redirect(url_for("dashboard"))

    title = request.form.get("title", "").strip()

    if not title:
        flash("Task title cannot be empty.", "danger")
        return redirect(url_for("view_list", list_id=list_id))

    new_task = Task(
        title=title,
        list_id=list_id
    )

    db.session.add(new_task)
    db.session.commit()

    flash("Task added.", "success")
    return redirect(url_for("view_list", list_id=list_id))

@app.route("/share/<int:list_id>", methods=["POST"])
@login_required
def share_list(list_id):
    todo_list = db.session.get(TodoList, list_id)
    if not todo_list or todo_list.owner_id != session["user_id"]:
        flash("Only the owner can share this list.", "danger")
        return redirect(url_for("dashboard"))

    username = request.form.get("username", "").strip()

    if not username:
        flash("Enter a username to share with.", "danger")
        return redirect(url_for("view_list", list_id=list_id))

    user = User.query.filter_by(username=username).first()

    if not user:
        flash("User not found.", "danger")
        return redirect(url_for("view_list", list_id=list_id))

    if user.id == session["user_id"]:
        flash("You already own this list.", "warning")
        return redirect(url_for("view_list", list_id=list_id))

    existing_access = SharedAccess.query.filter_by(
        list_id=list_id,
        user_id=user.id
    ).first()

    if existing_access:
        flash("This list is already shared with that user.", "warning")
        return redirect(url_for("view_list", list_id=list_id))

    shared = SharedAccess(
        list_id=list_id,
        user_id=user.id
    )

    db.session.add(shared)
    db.session.commit()
    flash(f"List shared with {username}.", "success")

    return redirect(url_for("view_list", list_id=list_id))

# Toggle task completion

@app.route("/toggle/<int:task_id>", methods=["POST"])
@login_required
def toggle(task_id):
    task = db.session.get(Task, task_id)
    if not task:
        flash("Task not found.", "danger")
        return redirect(url_for("dashboard"))

    todo_list, _ = get_list_for_user(task.list_id, session["user_id"])
    if not todo_list:
        flash("You cannot edit tasks in this list.", "danger")
        return redirect(url_for("dashboard"))

    task.completed = not task.completed

    db.session.commit()
    flash("Task updated.", "success")

    return redirect(url_for("view_list", list_id=task.list_id))


@app.route("/delete_task/<int:task_id>", methods=["POST"])
@login_required
def delete_task(task_id):
    task = db.session.get(Task, task_id)
    if not task:
        flash("Task not found.", "danger")
        return redirect(url_for("dashboard"))

    todo_list, _ = get_list_for_user(task.list_id, session["user_id"])
    if not todo_list:
        flash("You cannot delete tasks in this list.", "danger")
        return redirect(url_for("dashboard"))

    list_id = task.list_id
    db.session.delete(task)
    db.session.commit()
    flash("Task deleted.", "success")
    return redirect(url_for("view_list", list_id=list_id))


@app.route("/delete_list/<int:list_id>", methods=["POST"])
@login_required
def delete_list(list_id):
    todo_list = db.session.get(TodoList, list_id)
    if not todo_list:
        flash("List not found.", "danger")
        return redirect(url_for("dashboard"))

    if todo_list.owner_id != session["user_id"]:
        flash("Only the owner can delete a list.", "danger")
        return redirect(url_for("dashboard"))

    SharedAccess.query.filter_by(list_id=list_id).delete()
    db.session.delete(todo_list)
    db.session.commit()
    flash("List deleted.", "success")
    return redirect(url_for("dashboard"))


# Logout

@app.route("/logout")
def logout():
    session.pop("user_id", None)
    flash("You have been logged out.", "info")
    return redirect(url_for("login"))

if __name__ == "__main__":
    with app.app_context():
        db.create_all()
        app.run(debug=True)
