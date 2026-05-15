import sqlite3

from flask import Blueprint, flash, redirect, render_template, request, session, url_for
from werkzeug.security import check_password_hash, generate_password_hash

from lab5_core import (
    RIGHT_CREATE_USERS,
    RIGHT_DELETE_USERS,
    RIGHT_EDIT_USERS,
    RIGHT_VIEW_USERS,
    ROLE_ADMIN,
    check_rights,
    current_user,
    fio,
    get_db,
    has_right,
    validate_password,
    validate_user_form,
)

lab5 = Blueprint("lab5", __name__, url_prefix="/lab5", template_folder="templates")


@lab5.app_context_processor
def inject_auth():
    user = current_user()
    return {
        "lab5_current_user": user,
        "lab5_is_authenticated": user is not None,
        "lab5_can": lambda right, target_user_id=None: has_right(user, right, target_user_id=target_user_id),
    }


def get_roles():
    return get_db().execute("SELECT id, name FROM roles ORDER BY name").fetchall()


@lab5.route("/")
def index():
    rows = get_db().execute(
        """
        SELECT u.id, u.last_name, u.first_name, u.middle_name, r.name AS role_name
        FROM users u
        LEFT JOIN roles r ON r.id = u.role_id
        ORDER BY u.id
        """
    ).fetchall()
    users = [{"id": row["id"], "full_name": fio(row), "role_name": row["role_name"] or "—"} for row in rows]
    return render_template(
        "lab5/home.html",
        title="Лабораторная работа №5",
        users=users,
        RIGHT_CREATE_USERS=RIGHT_CREATE_USERS,
        RIGHT_VIEW_USERS=RIGHT_VIEW_USERS,
        RIGHT_EDIT_USERS=RIGHT_EDIT_USERS,
        RIGHT_DELETE_USERS=RIGHT_DELETE_USERS,
    )


@lab5.route("/login/", methods=["GET", "POST"])
def login():
    if current_user() is not None:
        return redirect(url_for("lab5.index"))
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
            session["lab5_user_id"] = user["id"]
            session.permanent = remember
            flash("Вы успешно вошли в систему.", "success")
            if next_page and next_page.startswith("/"):
                return redirect(next_page)
            return redirect(url_for("lab5.index"))
        flash("Неверно введённые данные.", "danger")
    return render_template("lab5/login.html", title="Вход", next_arg=request.args.get("next", ""))


@lab5.route("/logout/")
def logout():
    session.pop("lab5_user_id", None)
    return redirect(url_for("lab5.index"))


@lab5.route("/users/<int:user_id>/")
@check_rights(RIGHT_VIEW_USERS)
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
        return redirect(url_for("lab5.index"))
    return render_template("lab5/user_detail.html", title="Просмотр пользователя", user=user)


@lab5.route("/users/create/", methods=["GET", "POST"])
@check_rights(RIGHT_CREATE_USERS)
def user_create():
    roles = get_roles()
    form = {"login": "", "last_name": "", "first_name": "", "middle_name": "", "role_id": ""}
    errors = {}
    if request.method == "POST":
        errors, normalized = validate_user_form(request.form, is_edit=False, allow_role_change=True)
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
                return redirect(url_for("lab5.index"))
            except sqlite3.IntegrityError:
                errors["login"] = "Пользователь с таким логином уже существует."
            except sqlite3.Error:
                flash("Не удалось создать пользователя.", "danger")
        flash("Проверьте корректность введённых данных.", "danger")
    return render_template(
        "lab5/user_form_page.html",
        title="Создание пользователя",
        page_title="Создание пользователя",
        submit_text="Сохранить",
        is_edit=False,
        form=form,
        errors=errors,
        roles=roles,
        role_disabled=False,
    )


@lab5.route("/users/<int:user_id>/edit/", methods=["GET", "POST"])
@check_rights(RIGHT_EDIT_USERS)
def user_edit(user_id):
    db = get_db()
    db_user = db.execute(
        "SELECT id, last_name, first_name, middle_name, role_id FROM users WHERE id = ?",
        (user_id,),
    ).fetchone()
    if db_user is None:
        flash("Пользователь не найден.", "warning")
        return redirect(url_for("lab5.index"))

    me = current_user()
    allow_role_change = me["role_name"] == ROLE_ADMIN
    roles = get_roles()
    form = {
        "last_name": db_user["last_name"] or "",
        "first_name": db_user["first_name"] or "",
        "middle_name": db_user["middle_name"] or "",
        "role_id": db_user["role_id"] or "",
    }
    errors = {}
    if request.method == "POST":
        errors, normalized = validate_user_form(
            request.form,
            is_edit=True,
            allow_role_change=allow_role_change,
        )
        form.update(
            {
                "last_name": normalized["last_name"],
                "first_name": normalized["first_name"],
                "middle_name": normalized["middle_name"],
                "role_id": db_user["role_id"] if not allow_role_change else normalized["role_id"] or "",
            }
        )
        role_to_store = db_user["role_id"] if not allow_role_change else normalized["role_id"]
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
                        role_to_store,
                        user_id,
                    ),
                )
                db.commit()
                flash("Пользователь успешно обновлён.", "success")
                return redirect(url_for("lab5.index"))
            except sqlite3.Error:
                flash("Не удалось обновить пользователя.", "danger")
        flash("Проверьте корректность введённых данных.", "danger")

    return render_template(
        "lab5/user_form_page.html",
        title="Редактирование пользователя",
        page_title="Редактирование пользователя",
        submit_text="Сохранить",
        is_edit=True,
        form=form,
        errors=errors,
        roles=roles,
        role_disabled=not allow_role_change,
    )


@lab5.route("/users/<int:user_id>/delete/", methods=["POST"])
@check_rights(RIGHT_DELETE_USERS)
def user_delete(user_id):
    db = get_db()
    if db.execute("SELECT id FROM users WHERE id = ?", (user_id,)).fetchone() is None:
        flash("Пользователь не найден.", "warning")
        return redirect(url_for("lab5.index"))
    try:
        db.execute("DELETE FROM users WHERE id = ?", (user_id,))
        db.commit()
        flash("Пользователь успешно удалён.", "success")
    except sqlite3.Error:
        flash("Не удалось удалить пользователя.", "danger")
    return redirect(url_for("lab5.index"))


@lab5.route("/change-password/", methods=["GET", "POST"])
def change_password():
    me = current_user()
    if me is None:
        flash("Для доступа к запрашиваемой странице необходимо пройти процедуру аутентификации.", "warning")
        return redirect(url_for("lab5.login", next=request.path))
    errors = {}
    if request.method == "POST":
        old_password = request.form.get("old_password", "")
        new_password = request.form.get("new_password", "")
        new_password_confirm = request.form.get("new_password_confirm", "")

        user = get_db().execute(
            "SELECT password_hash FROM users WHERE id = ?",
            (me["id"],),
        ).fetchone()
        if user is None or not check_password_hash(user["password_hash"], old_password):
            errors["old_password"] = "Старый пароль введён неверно."
        password_errors = validate_password(new_password)
        if not new_password:
            errors["new_password"] = "Поле не может быть пустым."
        elif password_errors:
            errors["new_password"] = password_errors[0]
        if new_password != new_password_confirm:
            errors["new_password_confirm"] = "Пароли не совпадают."
        if errors:
            flash("Проверьте корректность введённых данных.", "danger")
        else:
            get_db().execute(
                "UPDATE users SET password_hash = ? WHERE id = ?",
                (generate_password_hash(new_password), me["id"]),
            )
            get_db().commit()
            flash("Пароль успешно изменён.", "success")
            return redirect(url_for("lab5.index"))
    return render_template("lab5/change_password.html", title="Изменить пароль", errors=errors)
