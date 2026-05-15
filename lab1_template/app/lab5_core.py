import os
import re
import sqlite3
from datetime import timedelta
from functools import wraps

from flask import current_app, flash, g, redirect, request, session, url_for
from werkzeug.security import generate_password_hash

LOGIN_RE = re.compile(r"^[A-Za-z0-9]{5,}$")
PASSWORD_ALLOWED_RE = re.compile(
    r"""^[A-Za-zА-Яа-яЁё0-9~!?@#$%^&*_\-+\(\)\[\]\{\}><\/\\|"'.,:;]+$"""
)

ROLE_ADMIN = "Администратор"
ROLE_USER = "Пользователь"

RIGHT_CREATE_USERS = "create_users"
RIGHT_EDIT_USERS = "edit_users"
RIGHT_VIEW_USERS = "view_users"
RIGHT_DELETE_USERS = "delete_users"
RIGHT_VIEW_LOGS = "view_logs"


def get_db():
    if "lab5_db" not in g:
        g.lab5_db = sqlite3.connect(current_app.config["LAB5_DATABASE"])
        g.lab5_db.row_factory = sqlite3.Row
        g.lab5_db.execute("PRAGMA foreign_keys = ON")
    return g.lab5_db


def close_db(_=None):
    db = g.pop("lab5_db", None)
    if db is not None:
        db.close()


def init_db():
    db = get_db()
    db.executescript(
        """
        CREATE TABLE IF NOT EXISTS roles (
            id INTEGER PRIMARY KEY AUTOINCREMENT,
            name TEXT NOT NULL UNIQUE,
            description TEXT
        );

        CREATE TABLE IF NOT EXISTS users (
            id INTEGER PRIMARY KEY AUTOINCREMENT,
            login TEXT NOT NULL UNIQUE,
            password_hash TEXT NOT NULL,
            last_name TEXT,
            first_name TEXT NOT NULL,
            middle_name TEXT,
            role_id INTEGER,
            created_at TEXT NOT NULL DEFAULT CURRENT_TIMESTAMP,
            FOREIGN KEY(role_id) REFERENCES roles(id) ON DELETE SET NULL
        );

        CREATE TABLE IF NOT EXISTS visit_logs (
            id INTEGER PRIMARY KEY AUTOINCREMENT,
            path VARCHAR(100) NOT NULL,
            user_id INTEGER,
            created_at TEXT NOT NULL DEFAULT CURRENT_TIMESTAMP,
            FOREIGN KEY(user_id) REFERENCES users(id) ON DELETE SET NULL
        );
        """
    )
    if db.execute("SELECT 1 FROM roles LIMIT 1").fetchone() is None:
        db.execute(
            "INSERT INTO roles (name, description) VALUES (?, ?)",
            (ROLE_ADMIN, "Полный доступ"),
        )
        db.execute(
            "INSERT INTO roles (name, description) VALUES (?, ?)",
            (ROLE_USER, "Ограниченный доступ"),
        )
    if db.execute("SELECT 1 FROM users LIMIT 1").fetchone() is None:
        admin_role_id = db.execute("SELECT id FROM roles WHERE name = ?", (ROLE_ADMIN,)).fetchone()["id"]
        db.execute(
            """
            INSERT INTO users (login, password_hash, last_name, first_name, middle_name, role_id)
            VALUES (?, ?, ?, ?, ?, ?)
            """,
            (
                "admin01",
                generate_password_hash("Admin123!"),
                "Администратор",
                "Главный",
                "Системы",
                admin_role_id,
            ),
        )
    db.commit()


def current_user():
    user_id = session.get("lab5_user_id")
    if user_id is None:
        return None
    return get_db().execute(
        """
        SELECT u.id, u.login, u.last_name, u.first_name, u.middle_name, u.role_id, r.name AS role_name
        FROM users u
        LEFT JOIN roles r ON r.id = u.role_id
        WHERE u.id = ?
        """,
        (user_id,),
    ).fetchone()


def is_authenticated():
    return current_user() is not None


def can_view_target(current, target_user_id):
    if current is None:
        return False
    if current["role_name"] == ROLE_ADMIN:
        return True
    return current["role_name"] == ROLE_USER and int(current["id"]) == int(target_user_id)


def has_right(user, right, target_user_id=None):
    if user is None:
        return False
    if user["role_name"] == ROLE_ADMIN:
        return right in {
            RIGHT_CREATE_USERS,
            RIGHT_EDIT_USERS,
            RIGHT_VIEW_USERS,
            RIGHT_DELETE_USERS,
            RIGHT_VIEW_LOGS,
        }
    if user["role_name"] == ROLE_USER:
        if right in {RIGHT_EDIT_USERS, RIGHT_VIEW_USERS}:
            return target_user_id is not None and int(user["id"]) == int(target_user_id)
        if right == RIGHT_VIEW_LOGS:
            return True
    return False


def check_rights(right):
    def decorator(view):
        @wraps(view)
        def wrapped(*args, **kwargs):
            user = current_user()
            if user is None:
                flash(
                    "Для доступа к запрашиваемой странице необходимо пройти процедуру аутентификации.",
                    "warning",
                )
                return redirect(url_for("lab5.login", next=request.path))
            target_user_id = kwargs.get("user_id")
            if not has_right(user, right, target_user_id=target_user_id):
                flash("У вас недостаточно прав для доступа к данной странице.", "warning")
                return redirect(url_for("lab5.index"))
            return view(*args, **kwargs)

        return wrapped

    return decorator


def fio(row):
    return " ".join(part for part in [row["last_name"], row["first_name"], row["middle_name"]] if part)


def validate_password(password):
    errors = []
    if len(password) < 8:
        errors.append("Пароль должен содержать не менее 8 символов.")
    if len(password) > 128:
        errors.append("Пароль должен содержать не более 128 символов.")
    if " " in password:
        errors.append("Пароль не должен содержать пробелы.")
    if not re.search(r"[A-ZА-ЯЁ]", password):
        errors.append("Пароль должен содержать хотя бы одну заглавную букву.")
    if not re.search(r"[a-zа-яё]", password):
        errors.append("Пароль должен содержать хотя бы одну строчную букву.")
    if not re.search(r"[0-9]", password):
        errors.append("Пароль должен содержать хотя бы одну цифру.")
    if not PASSWORD_ALLOWED_RE.match(password):
        errors.append("Пароль содержит недопустимые символы.")
    return errors


def validate_user_form(form, is_edit=False, allow_role_change=True):
    errors = {}
    login_value = form.get("login", "").strip()
    password = form.get("password", "")
    last_name = form.get("last_name", "").strip()
    first_name = form.get("first_name", "").strip()
    middle_name = form.get("middle_name", "").strip()
    role_id = form.get("role_id", "").strip()

    if not is_edit:
        if not login_value:
            errors["login"] = "Поле не может быть пустым."
        elif not LOGIN_RE.match(login_value):
            errors["login"] = "Логин: только латинские буквы/цифры, минимум 5 символов."
        if not password:
            errors["password"] = "Поле не может быть пустым."
        else:
            password_errors = validate_password(password)
            if password_errors:
                errors["password"] = password_errors[0]

    if not last_name:
        errors["last_name"] = "Поле не может быть пустым."
    if not first_name:
        errors["first_name"] = "Поле не может быть пустым."

    normalized_role = None
    if allow_role_change and role_id:
        if role_id.isdigit():
            normalized_role = int(role_id)
        else:
            errors["role_id"] = "Роль указана некорректно."

    return errors, {
        "login": login_value,
        "password": password,
        "last_name": last_name,
        "first_name": first_name,
        "middle_name": middle_name,
        "role_id": normalized_role,
    }


def init_lab5(app):
    app.config.setdefault("PERMANENT_SESSION_LIFETIME", timedelta(days=30))
    os.makedirs(app.instance_path, exist_ok=True)
    app.config.setdefault("LAB5_DATABASE", os.path.join(app.instance_path, "lab5.sqlite3"))
    app.teardown_appcontext(close_db)
    with app.app_context():
        init_db()

    @app.before_request
    def write_visit_log():
        if request.path.startswith("/static/"):
            return
        db = get_db()
        db.execute(
            "INSERT INTO visit_logs (path, user_id) VALUES (?, ?)",
            (request.path[:100], session.get("lab5_user_id")),
        )
        db.commit()
