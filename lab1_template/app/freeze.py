"""Собирает статический сайт для GitHub Pages (Frozen-Flask)."""
from flask_frozen import Freezer

from app import app, posts_list

app.config["FREEZER_RELATIVE_URLS"] = True
app.config["FREEZER_DESTINATION"] = "build"
app.config["FREEZER_IGNORE_MIMETYPE_WARNINGS"] = True

freezer = Freezer(app)


@freezer.register_generator
def post():
    """Имя функции = endpoint Flask для /posts/<int:index>."""
    for i in range(len(posts_list())):
        yield {"index": i}


if __name__ == "__main__":
    freezer.freeze()
