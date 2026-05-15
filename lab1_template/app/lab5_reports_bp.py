import csv
from io import StringIO

from flask import Blueprint, Response, render_template, request

from lab5_core import RIGHT_VIEW_LOGS, check_rights, current_user, fio, get_db

lab5_reports = Blueprint("lab5_reports", __name__, url_prefix="/lab5/visits", template_folder="templates")


def _format_dt(value):
    if not value:
        return ""
    return value.replace("-", ".").replace("T", " ")


def _logs_query_for_user(user):
    if user["role_name"] == "Администратор":
        return (
            """
            SELECT vl.id, vl.path, vl.created_at, u.last_name, u.first_name, u.middle_name
            FROM visit_logs vl
            LEFT JOIN users u ON u.id = vl.user_id
            ORDER BY vl.created_at DESC, vl.id DESC
            """,
            (),
        )
    return (
        """
        SELECT vl.id, vl.path, vl.created_at, u.last_name, u.first_name, u.middle_name
        FROM visit_logs vl
        LEFT JOIN users u ON u.id = vl.user_id
        WHERE vl.user_id = ?
        ORDER BY vl.created_at DESC, vl.id DESC
        """,
        (user["id"],),
    )


@lab5_reports.route("/")
@check_rights(RIGHT_VIEW_LOGS)
def logs_index():
    user = current_user()
    page = max(1, request.args.get("page", default=1, type=int))
    per_page = 10
    query, params = _logs_query_for_user(user)
    db = get_db()
    count_query = f"SELECT COUNT(1) AS total FROM ({query}) q"
    total = db.execute(count_query, params).fetchone()["total"]
    offset = (page - 1) * per_page
    rows = db.execute(f"{query} LIMIT ? OFFSET ?", (*params, per_page, offset)).fetchall()
    items = []
    for row in rows:
        visitor = fio(row) if row["first_name"] else "Неаутентифицированный пользователь"
        items.append(
            {
                "path": row["path"],
                "visitor": visitor,
                "created_at": _format_dt(row["created_at"]),
            }
        )
    total_pages = max(1, (total + per_page - 1) // per_page)
    return render_template(
        "lab5/visit_logs.html",
        title="Журнал посещений",
        items=items,
        page=page,
        total_pages=total_pages,
    )


def _page_stats(user):
    db = get_db()
    if user["role_name"] == "Администратор":
        return db.execute(
            """
            SELECT path, COUNT(*) AS visits
            FROM visit_logs
            GROUP BY path
            ORDER BY visits DESC, path
            """
        ).fetchall()
    return db.execute(
        """
        SELECT path, COUNT(*) AS visits
        FROM visit_logs
        WHERE user_id = ?
        GROUP BY path
        ORDER BY visits DESC, path
        """,
        (user["id"],),
    ).fetchall()


@lab5_reports.route("/pages/")
@check_rights(RIGHT_VIEW_LOGS)
def pages_report():
    rows = _page_stats(current_user())
    return render_template("lab5/report_pages.html", title="Отчёт по страницам", rows=rows)


@lab5_reports.route("/pages/export/")
@check_rights(RIGHT_VIEW_LOGS)
def pages_report_export():
    rows = _page_stats(current_user())
    buf = StringIO()
    writer = csv.writer(buf)
    writer.writerow(["Страница", "Количество посещений"])
    for row in rows:
        writer.writerow([row["path"], row["visits"]])
    return Response(
        buf.getvalue(),
        mimetype="text/csv; charset=utf-8",
        headers={"Content-Disposition": "attachment; filename=report_pages.csv"},
    )


def _user_stats(user):
    db = get_db()
    if user["role_name"] == "Администратор":
        return db.execute(
            """
            SELECT vl.user_id, u.last_name, u.first_name, u.middle_name, COUNT(*) AS visits
            FROM visit_logs vl
            LEFT JOIN users u ON u.id = vl.user_id
            GROUP BY vl.user_id, u.last_name, u.first_name, u.middle_name
            ORDER BY visits DESC, u.last_name
            """
        ).fetchall()
    return db.execute(
        """
        SELECT vl.user_id, u.last_name, u.first_name, u.middle_name, COUNT(*) AS visits
        FROM visit_logs vl
        LEFT JOIN users u ON u.id = vl.user_id
        WHERE vl.user_id = ?
        GROUP BY vl.user_id, u.last_name, u.first_name, u.middle_name
        ORDER BY visits DESC, u.last_name
        """,
        (user["id"],),
    ).fetchall()


@lab5_reports.route("/users/")
@check_rights(RIGHT_VIEW_LOGS)
def users_report():
    rows = _user_stats(current_user())
    return render_template("lab5/report_users.html", title="Отчёт по пользователям", rows=rows)


@lab5_reports.route("/users/export/")
@check_rights(RIGHT_VIEW_LOGS)
def users_report_export():
    rows = _user_stats(current_user())
    buf = StringIO()
    writer = csv.writer(buf)
    writer.writerow(["Пользователь", "Количество посещений"])
    for row in rows:
        name = fio(row) if row["first_name"] else "Неаутентифицированный пользователь"
        writer.writerow([name, row["visits"]])
    return Response(
        buf.getvalue(),
        mimetype="text/csv; charset=utf-8",
        headers={"Content-Disposition": "attachment; filename=report_users.csv"},
    )
