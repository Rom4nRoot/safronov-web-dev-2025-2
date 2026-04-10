import random
from functools import lru_cache

from faker import Faker
from flask import Blueprint, abort, render_template

fake = Faker()

lab1 = Blueprint(
    "lab1",
    __name__,
    url_prefix="/lab1",
    template_folder="templates",
)

images_ids = [
    "7d4e9175-95ea-4c5f-8be5-92a6b708bb3c",
    "2d2ab7df-cdbc-48a8-a936-35bba702def5",
    "6e12f3de-d5fd-4ebb-855b-8cbc485278b7",
    "afc2cfe7-5cac-4b80-9b9a-d5c65ef0c728",
    "cab5b7f2-774e-4884-a200-0c0180fa777f",
]


def generate_comments(replies=True):
    comments = []
    for _ in range(random.randint(1, 3)):
        comment = {"author": fake.name(), "text": fake.text()}
        if replies:
            comment["replies"] = generate_comments(replies=False)
        comments.append(comment)
    return comments


def generate_post(i):
    return {
        "title": "Заголовок поста",
        "text": fake.paragraph(nb_sentences=100),
        "author": fake.name(),
        "date": fake.date_time_between(start_date="-2y", end_date="now"),
        "image_id": f"{images_ids[i]}.jpg",
        "comments": generate_comments(),
    }


@lru_cache
def posts_list():
    return sorted([generate_post(i) for i in range(5)], key=lambda p: p["date"], reverse=True)


@lab1.route("/")
def index():
    return render_template("lab1/index.html")


@lab1.route("/posts/")
def posts():
    return render_template("lab1/posts.html", title="Посты", posts=posts_list())


@lab1.route("/posts/<int:index>/")
def post(index):
    posts = posts_list()
    if index < 0 or index >= len(posts):
        abort(404)
    p = posts[index]
    return render_template("lab1/post.html", title=p["title"], post=p)


@lab1.route("/about/")
def about():
    return render_template("lab1/about.html", title="Об авторе")
