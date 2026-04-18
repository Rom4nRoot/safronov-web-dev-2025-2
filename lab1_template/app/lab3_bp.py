from datetime import timedelta

from flask import Blueprint, flash, redirect, render_template, request, session, url_for
from flask_login import (
    LoginManager,
    UserMixin,
    current_user,
    login_required,
    login_user,
    logout_user,
)

login_manager = LoginManager()

USERS = {"user": "qwerty"}


class User(UserMixin):
    def __init__(self, user_id):
        self.id = user_id


@login_manager.user_loader
def load_user(user_id):
    if user_id in USERS:
        return User(user_id)
    return None


def init_auth(app):
    login_manager.init_app(app)
    login_manager.login_view = "lab3.login"
    login_manager.login_message = (
        "Для доступа к запрашиваемой странице необходимо пройти процедуру аутентификации."
    )
    login_manager.login_message_category = "warning"


lab3 = Blueprint("lab3", __name__, url_prefix="/lab3", template_folder="templates")


@lab3.route("/")
def index():
    return render_template("lab3/home.html", title="Лабораторная работа №3")


@lab3.route("/counter/")
def counter():
    n = session.get("lab3_visits", 0) + 1
    session["lab3_visits"] = n
    return render_template("lab3/counter.html", title="Счётчик посещений", count=n)


@lab3.route("/login/", methods=["GET", "POST"])
def login():
    if current_user.is_authenticated:
        return redirect(url_for("lab3.index"))
    if request.method == "POST":
        username = request.form.get("username", "")
        password = request.form.get("password", "")
        remember = request.form.get("remember") == "on"
        next_page = request.form.get("next") or request.args.get("next")
        if username in USERS and USERS[username] == password:
            login_user(
                User(username),
                remember=remember,
                duration=timedelta(days=30),
            )
            flash("Вы успешно вошли в систему.", "success")
            if next_page and next_page.startswith("/"):
                return redirect(next_page)
            return redirect(url_for("lab3.index"))
        flash("Неверно введённые данные.", "danger")
    return render_template(
        "lab3/login.html",
        title="Вход",
        next_arg=request.args.get("next", ""),
    )


@lab3.route("/logout/")
@login_required
def logout():
    logout_user()
    return redirect(url_for("lab3.index"))


@lab3.route("/secret/")
@login_required
def secret():
    return render_template("lab3/secret.html", title="Секретная страница")
