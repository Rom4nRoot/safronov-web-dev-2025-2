from flask import Blueprint, make_response, render_template, request

from lab2_phone import validate_phone

COOKIE_NAME = "lr2_flag"

lab2 = Blueprint(
    "lab2",
    __name__,
    url_prefix="/lab2",
    template_folder="templates",
)


@lab2.route("/")
def index():
    return render_template("lab2/index.html", title="Лабораторная работа №2")


@lab2.route("/url-params/")
def url_params():
    return render_template(
        "lab2/url_params.html",
        title="Параметры URL",
        params=list(request.args.items(multi=True)),
    )


@lab2.route("/headers/")
def headers_page():
    rows = [(k, v) for k, v in request.headers.items()]
    return render_template(
        "lab2/headers.html",
        title="Заголовки запроса",
        headers=rows,
    )


@lab2.route("/cookies/")
def cookies_page():
    if COOKIE_NAME in request.cookies:
        msg = "Cookie удалена."
        html = render_template(
            "lab2/cookies.html",
            title="Cookie",
            message=msg,
            jar=dict(request.cookies),
        )
        out = make_response(html)
        out.delete_cookie(COOKIE_NAME)
        return out
    msg = "Cookie установлена."
    html = render_template(
        "lab2/cookies.html",
        title="Cookie",
        message=msg,
        jar=dict(request.cookies),
    )
    out = make_response(html)
    out.set_cookie(COOKIE_NAME, "1", max_age=86400)
    return out


@lab2.route("/form-params/", methods=["GET", "POST"])
def form_params():
    if request.method == "POST":
        fields = list(request.form.items(multi=True))
    else:
        fields = []
    return render_template(
        "lab2/form_params.html",
        title="Параметры формы",
        fields=fields,
    )


@lab2.route("/phone/", methods=["GET", "POST"])
def phone():
    error = None
    value = ""
    success_format = None
    if request.method == "POST":
        value = request.form.get("phone", "")
        ok, err, fmt = validate_phone(value)
        if ok:
            success_format = fmt
        else:
            error = err
    return render_template(
        "lab2/phone.html",
        title="Проверка телефона",
        error=error,
        value=value,
        success_format=success_format,
    )
