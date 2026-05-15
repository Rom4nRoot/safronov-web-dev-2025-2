from datetime import timedelta

from flask import Flask, render_template

from lab1_bp import lab1
from lab2_bp import lab2
from lab3_bp import init_auth, lab3
from lab4_bp import init_lab4, lab4
from lab5_bp import lab5
from lab5_core import init_lab5
from lab5_reports_bp import lab5_reports


def create_app(test_config=None):
    app = Flask(__name__)
    app.config["SECRET_KEY"] = "course-lab-secret-key"
    app.config["REMEMBER_COOKIE_DURATION"] = timedelta(days=30)
    if test_config:
        app.config.update(test_config)
    init_auth(app)
    init_lab4(app)
    init_lab5(app)
    app.register_blueprint(lab1)
    app.register_blueprint(lab2)
    app.register_blueprint(lab3)
    app.register_blueprint(lab4)
    app.register_blueprint(lab5)
    app.register_blueprint(lab5_reports)

    @app.route("/")
    def labs_hub():
        return render_template("hub.html", title="Лабораторные работы")

    return app


app = create_app()
application = app
