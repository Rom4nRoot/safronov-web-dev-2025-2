from datetime import timedelta

from flask import Flask, render_template

from lab1_bp import lab1
from lab2_bp import lab2
from lab3_bp import init_auth, lab3


def create_app():
    app = Flask(__name__)
    app.config["SECRET_KEY"] = "course-lab-secret-key"
    app.config["REMEMBER_COOKIE_DURATION"] = timedelta(days=30)
    init_auth(app)
    app.register_blueprint(lab1)
    app.register_blueprint(lab2)
    app.register_blueprint(lab3)

    @app.route("/")
    def labs_hub():
        return render_template("hub.html", title="Лабораторные работы")

    return app


app = create_app()
application = app
