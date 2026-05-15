import os
import re
import sqlite3
from datetime import timedelta
from functools import wraps

from flask import (
    Blueprint,
    current_app,
    flash,
    g,
    redirect,
    render_template,
    request,
    session,
    url_for,
)
from werkzeug.security import check_password_hash, generate_password_hash

LOGIN_RE = re.compile(r"^[A-Za-z0-9]{5,}$")
PASSWORD_ALLOWED_RE = re.compile(
    r"""^[A-Za-zА-Яа-яЁё0-9~!?@#$%^&*_\-+\(\)\[\]\{\}><\/\\|"'.,:;]+$"""
)

lab4 = Blueprint("lab4", __name__, url_prefix="/lab4", template_folder="templates")


def get_db():
    if "lab4_db" not in g:
        g.lab4_db = sqlite3.connect(current_app.config["LAB4_DATABASE"])
        g.lab4_db.row_factory = sqlite3.Row
        g.lab4_db.execute("PRAGMA foreign_keys = ON")
    return g.lab4_db


def close_db(_=None):
    db = g.pop("lab4_db", None)
    if db is not None:
        db.close()


def init_db():
    db = get_db()
    db.executescript(
        """
        CREATE TABLE IF NOT EXISTS roles (
            id INTEGER PRIMARY KEY AUTOINCREMENT,
            name TEXT NOT NULL,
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
        """
    )
    if db.execute("SELECT 1 FROM roles LIMIT 1").fetchone() is None:
        db.execute(
            "INSERT INTO roles (name, description) VALUES (?, ?)",
            ("Администратор", "Полный доступ к системе"),
        )
        db.execute(
            "INSERT INTO roles (name, description) VALUES (?, ?)",
            ("Пользователь", "Базовый доступ"),
        )
    if db.execute("SELECT 1 FROM users LIMIT 1").fetchone() is None:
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
                1,
            ),
        )
    db.commit()


def init_lab4(app):
    app.config.setdefault("PERMANENT_SESSION_LIFETIME", timedelta(days=30))
    os.makedirs(app.instance_path, exist_ok=True)
    app.config.setdefault(
        "LAB4_DATABASE",
        os.path.join(app.instance_path, "lab4.sqlite3"),
    )
    app.teardown_appcontext(close_db)
    with app.app_context():
        init_db()


def is_authenticated():
    return session.get("lab4_user_id") is not None


def current_lab4_user():
    user_id = session.get("lab4_user_id")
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


def login_required(view):
    @wraps(view)
    def wrapped(*args, **kwargs):
        if not is_authenticated():
            flash(
                "Для доступа к запрашиваемой странице необходимо пройти процедуру аутентификации.",
                "warning",
            )
            return redirect(url_for("lab4.login", next=request.path))
        return view(*args, **kwargs)

    return wrapped


@lab4.app_context_processor
def inject_auth_state():
    return {
        "lab4_is_authenticated": is_authenticated(),
        "lab4_current_user": current_lab4_user(),
    }


def get_roles():
    return get_db().execute("SELECT id, name FROM roles ORDER BY name").fetchall()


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


def validate_user_form(form, is_edit=False):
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

    role = None
    if role_id:
        if role_id.isdigit():
            role = int(role_id)
        else:
            errors["role_id"] = "Роль указана некорректно."

    return errors, {
        "login": login_value,
        "password": password,
        "last_name": last_name,
        "first_name": first_name,
        "middle_name": middle_name,
        "role_id": role,
    }


@lab4.route("/")
def index():
    rows = get_db().execute(
        """
        SELECT u.id, u.last_name, u.first_name, u.middle_name, r.name AS role_name
        FROM users u
        LEFT JOIN roles r ON r.id = u.role_id
        ORDER BY u.id
        """
    ).fetchall()
    users = [
        {"id": row["id"], "full_name": fio(row), "role_name": row["role_name"] or "—"}
        for row in rows
    ]
    return render_template("lab4/home.html", title="Лабораторная работа №4", users=users)


@lab4.route("/login/", methods=["GET", "POST"])
def login():
    if is_authenticated():
        return redirect(url_for("lab4.index"))
    if request.method == "POST":
        login_value = request.form.get("login", "").strip()
        password = request.form.get("password", "")
        remember = request.form.get("remember") == "on"
        next_page = request.form.get("next") or request.args.get("next")
        user = get_db().execute(
            "SELECT id, password_hash FROM users WHERE login = ?",
            (login_value,),
        ).fetchone()
        if user and check_password_hash(user["password_hash"], password):
            session["lab4_user_id"] = user["id"]
            session.permanent = remember
            flash("Вы успешно вошли в систему.", "success")
            if next_page and next_page.startswith("/"):
                return redirect(next_page)
            return redirect(url_for("lab4.index"))
        flash("Неверно введённые данные.", "danger")
    return render_template(
        "lab4/login.html",
        title="Вход",
        next_arg=request.args.get("next", ""),
    )


@lab4.route("/logout/")
@login_required
def logout():
    session.pop("lab4_user_id", None)
    return redirect(url_for("lab4.index"))


@lab4.route("/users/<int:user_id>/")
def user_detail(user_id):
    user = get_db().execute(
        """
        SELECT u.id, u.login, u.last_name, u.first_name, u.middle_name, r.name AS role_name
        FROM users u
        LEFT JOIN roles r ON r.id = u.role_id
        WHERE u.id = ?
        """,
        (user_id,),
    ).fetchone()
    if user is None:
        flash("Пользователь не найден.", "warning")
        return redirect(url_for("lab4.index"))
    return render_template("lab4/user_detail.html", title="Просмотр пользователя", user=user)


@lab4.route("/users/create/", methods=["GET", "POST"])
@login_required
def user_create():
    roles = get_roles()
    form = {"login": "", "last_name": "", "first_name": "", "middle_name": "", "role_id": ""}
    errors = {}
    if request.method == "POST":
        errors, normalized = validate_user_form(request.form, is_edit=False)
        form.update(
            {
                "login": normalized["login"],
                "last_name": normalized["last_name"],
                "first_name": normalized["first_name"],
                "middle_name": normalized["middle_name"],
                "role_id": normalized["role_id"] or "",
            }
        )
        if not errors:
            try:
                get_db().execute(
                    """
                    INSERT INTO users (login, password_hash, last_name, first_name, middle_name, role_id)
                    VALUES (?, ?, ?, ?, ?, ?)
                    """,
                    (
                        normalized["login"],
                        generate_password_hash(normalized["password"]),
                        normalized["last_name"],
                        normalized["first_name"],
                        normalized["middle_name"] or None,
                        normalized["role_id"],
                    ),
                )
                get_db().commit()
                flash("Пользователь успешно создан.", "success")
                return redirect(url_for("lab4.index"))
            except sqlite3.IntegrityError:
                errors["login"] = "Пользователь с таким логином уже существует."
            except sqlite3.Error:
                flash("Не удалось создать пользователя.", "danger")
        flash("Проверьте корректность введённых данных.", "danger")
    return render_template(
        "lab4/user_form_page.html",
        title="Создание пользователя",
        page_title="Создание пользователя",
        submit_text="Сохранить",
        is_edit=False,
        form=form,
        errors=errors,
        roles=roles,
    )


@lab4.route("/users/<int:user_id>/edit/", methods=["GET", "POST"])
@login_required
def user_edit(user_id):
    db = get_db()
    db_user = db.execute(
        "SELECT id, last_name, first_name, middle_name, role_id FROM users WHERE id = ?",
        (user_id,),
    ).fetchone()
    if db_user is None:
        flash("Пользователь не найден.", "warning")
        return redirect(url_for("lab4.index"))

    roles = get_roles()
    form = {
        "last_name": db_user["last_name"] or "",
        "first_name": db_user["first_name"] or "",
        "middle_name": db_user["middle_name"] or "",
        "role_id": db_user["role_id"] or "",
    }
    errors = {}
    if request.method == "POST":
        errors, normalized = validate_user_form(request.form, is_edit=True)
        form.update(
            {
                "last_name": normalized["last_name"],
                "first_name": normalized["first_name"],
                "middle_name": normalized["middle_name"],
                "role_id": normalized["role_id"] or "",
            }
        )
        if not errors:
            try:
                db.execute(
                    """
                    UPDATE users
                    SET last_name = ?, first_name = ?, middle_name = ?, role_id = ?
                    WHERE id = ?
                    """,
                    (
                        normalized["last_name"],
                        normalized["first_name"],
                        normalized["middle_name"] or None,
                        normalized["role_id"],
                        user_id,
                    ),
                )
                db.commit()
                flash("Пользователь успешно обновлён.", "success")
                return redirect(url_for("lab4.index"))
            except sqlite3.Error:
                flash("Не удалось обновить пользователя.", "danger")
        flash("Проверьте корректность введённых данных.", "danger")

    return render_template(
        "lab4/user_form_page.html",
        title="Редактирование пользователя",
        page_title="Редактирование пользователя",
        submit_text="Сохранить",
        is_edit=True,
        form=form,
        errors=errors,
        roles=roles,
    )


@lab4.route("/users/<int:user_id>/delete/", methods=["POST"])
@login_required
def user_delete(user_id):
    db = get_db()
    if db.execute("SELECT id FROM users WHERE id = ?", (user_id,)).fetchone() is None:
        flash("Пользователь не найден.", "warning")
        return redirect(url_for("lab4.index"))
    try:
        db.execute("DELETE FROM users WHERE id = ?", (user_id,))
        db.commit()
        flash("Пользователь успешно удалён.", "success")
    except sqlite3.Error:
        flash("Не удалось удалить пользователя.", "danger")
    return redirect(url_for("lab4.index"))


@lab4.route("/change-password/", methods=["GET", "POST"])
@login_required
def change_password():
    errors = {}
    if request.method == "POST":
        old_password = request.form.get("old_password", "")
        new_password = request.form.get("new_password", "")
        new_password_confirm = request.form.get("new_password_confirm", "")

        user = get_db().execute(
            "SELECT password_hash FROM users WHERE id = ?",
            (session["lab4_user_id"],),
        ).fetchone()
        if user is None or not check_password_hash(user["password_hash"], old_password):
            errors["old_password"] = "Старый пароль введён неверно."

        new_password_errors = validate_password(new_password)
        if not new_password:
            errors["new_password"] = "Поле не может быть пустым."
        elif new_password_errors:
            errors["new_password"] = new_password_errors[0]

        if new_password != new_password_confirm:
            errors["new_password_confirm"] = "Пароли не совпадают."

        if errors:
            flash("Проверьте корректность введённых данных.", "danger")
        else:
            try:
                get_db().execute(
                    "UPDATE users SET password_hash = ? WHERE id = ?",
                    (generate_password_hash(new_password), session["lab4_user_id"]),
                )
                get_db().commit()
                flash("Пароль успешно изменён.", "success")
                return redirect(url_for("lab4.index"))
            except sqlite3.Error:
                flash("Не удалось изменить пароль.", "danger")
    return render_template("lab4/change_password.html", title="Изменить пароль", errors=errors)
