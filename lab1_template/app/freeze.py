from flask_frozen import Freezer

from app import app
from lab1_bp import posts_list

app.config["FREEZER_RELATIVE_URLS"] = True
app.config["FREEZER_DESTINATION"] = "build"
app.config["FREEZER_IGNORE_MIMETYPE_WARNINGS"] = True

freezer = Freezer(app)


@freezer.register_generator
def lab1_post_routes():
    for i in range(len(posts_list())):
        yield "lab1.post", {"index": i}


if __name__ == "__main__":
    freezer.freeze()
