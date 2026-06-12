from flask import Blueprint, render_template, redirect, url_for, flash, request
from flask_login import LoginManager, login_user, logout_user, login_required, current_user

from app.models import db
from app.repositories import UserRepository

user_repository = UserRepository(db)

bp = Blueprint('auth', __name__, url_prefix='/auth')


def init_login_manager(app):
    login_manager = LoginManager()
    login_manager.login_view = 'auth.login'
    login_manager.login_message = (
        'Для выполнения данного действия необходимо пройти процедуру аутентификации'
    )
    login_manager.login_message_category = 'warning'
    login_manager.user_loader(load_user)
    login_manager.init_app(app)


def load_user(user_id):
    return user_repository.get_user_by_id(user_id)


@bp.route('/login', methods=['GET', 'POST'])
def login():
    if current_user.is_authenticated:
        return redirect(url_for('main.index'))

    if request.method == 'POST':
        login_value = request.form.get('login', '').strip()
        password = request.form.get('password', '')
        remember = request.form.get('remember') == 'on'

        if login_value and password:
            user = user_repository.get_user_by_login(login_value)
            if user and user.check_password(password):
                login_user(user, remember=remember)
                next_page = request.args.get('next')
                return redirect(next_page or url_for('main.index'))

        flash(
            'Невозможно аутентифицироваться с указанными логином и паролем',
            'danger',
        )

    return render_template('auth/login.html')


@bp.route('/logout')
@login_required
def logout():
    logout_user()
    next_page = request.args.get('next') or request.referrer or url_for('main.index')
    return redirect(next_page)
