from functools import wraps

from flask import flash, redirect, request, url_for
from flask_login import current_user


def role_required(*role_names):
    def decorator(view):
        @wraps(view)
        def wrapped(*args, **kwargs):
            if not current_user.is_authenticated:
                flash(
                    'Для выполнения данного действия необходимо пройти процедуру аутентификации',
                    'warning',
                )
                return redirect(url_for('auth.login', next=request.full_path))

            if not current_user.has_role(*role_names):
                flash(
                    'У вас недостаточно прав для выполнения данного действия',
                    'danger',
                )
                return redirect(url_for('main.index'))

            return view(*args, **kwargs)

        return wrapped

    return decorator
