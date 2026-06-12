import os

from flask import Flask
from flask_migrate import Migrate
from sqlalchemy.exc import SQLAlchemyError

from app.models import db
from app.auth import bp as auth_bp, init_login_manager
from app.books import bp as books_bp
from app.book_collections import bp as collections_bp
from app.routes import bp as main_bp


def handle_sqlalchemy_error(err):
    error_msg = (
        'Возникла ошибка при подключении к базе данных. '
        'Повторите попытку позже.'
    )
    return f'{error_msg} (Подробнее: {err})', 500


def create_app(test_config=None):
    app = Flask(__name__, instance_relative_config=False)
    app.config.from_pyfile('config.py')

    if test_config:
        app.config.from_mapping(test_config)

    os.makedirs(app.config['UPLOAD_FOLDER'], exist_ok=True)

    db.init_app(app)
    migrations_dir = os.path.join(os.path.dirname(__file__), 'migrations')
    migrate = Migrate(app, db, directory=migrations_dir)

    init_login_manager(app)

    from app.utils import render_markdown
    app.jinja_env.filters['markdown'] = render_markdown

    app.register_blueprint(auth_bp)
    app.register_blueprint(books_bp)
    app.register_blueprint(collections_bp)
    app.register_blueprint(main_bp)
    app.errorhandler(SQLAlchemyError)(handle_sqlalchemy_error)

    return app


app = create_app()
