from flask import Flask, render_template

from lab1_bp import lab1
from lab2_bp import lab2


def create_app():
    app = Flask(__name__)
    app.register_blueprint(lab1)
    app.register_blueprint(lab2)

    @app.route("/")
    def labs_hub():
        return render_template("hub.html", title="Лабораторные работы")

    return app


app = create_app()
application = app
