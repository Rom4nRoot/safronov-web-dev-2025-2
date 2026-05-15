import sqlite3

import pytest
from werkzeug.security import generate_password_hash


@pytest.fixture(autouse=True)
def reset_lab5_db(app):
    db = sqlite3.connect(app.config["LAB5_DATABASE"])
    db.execute("DELETE FROM visit_logs")
    db.execute("DELETE FROM users")
    db.execute("DELETE FROM roles")
    db.execute(
        "INSERT INTO roles (id, name, description) VALUES (?, ?, ?)",
        (1, "Администратор", "Полный доступ"),
    )
    db.execute(
        "INSERT INTO roles (id, name, description) VALUES (?, ?, ?)",
        (2, "Пользователь", "Ограниченный доступ"),
    )
    db.commit()
    db.close()


def seed_user(app, login, role_id, password="Qwerty12!", last_name="Иванов", first_name="Иван"):
    db = sqlite3.connect(app.config["LAB5_DATABASE"])
    db.execute(
        """
        INSERT INTO users (login, password_hash, last_name, first_name, middle_name, role_id)
        VALUES (?, ?, ?, ?, ?, ?)
        """,
        (login, generate_password_hash(password), last_name, first_name, "Иванович", role_id),
    )
    db.commit()
    user_id = db.execute("SELECT id FROM users WHERE login = ?", (login,)).fetchone()[0]
    db.close()
    return user_id


def login(client, login_value, password="Qwerty12!"):
    return client.post("/lab5/login/", data={"login": login_value, "password": password}, follow_redirects=True)


def test_admin_sees_all_crud_actions(client, app):
    admin_id = seed_user(app, "admin01", role_id=1)
    _ = admin_id
    seed_user(app, "user01", role_id=2)
    login(client, "admin01")
    r = client.get("/lab5/")
    assert "Создание пользователя" in r.text
    assert "Удаление" in r.text
    assert "Редактирование" in r.text
    assert "Просмотр" in r.text


def test_user_sees_only_own_actions(client, app):
    user1 = seed_user(app, "user01", role_id=2, last_name="Петров", first_name="Петр")
    user2 = seed_user(app, "user02", role_id=2, last_name="Сидоров", first_name="Сидор")
    login(client, "user01")
    r = client.get("/lab5/")
    assert "Создание пользователя" not in r.text
    assert f"/lab5/users/{user1}/edit/" in r.text
    assert f"/lab5/users/{user2}/edit/" not in r.text
    assert f"/lab5/users/{user2}/" not in r.text


def test_user_cannot_open_other_profile_and_gets_flash(client, app):
    seed_user(app, "user01", role_id=2)
    other = seed_user(app, "user02", role_id=2)
    login(client, "user01")
    r = client.get(f"/lab5/users/{other}/", follow_redirects=True)
    assert "У вас недостаточно прав для доступа к данной странице." in r.text


def test_user_edit_form_has_disabled_role_field(client, app):
    uid = seed_user(app, "user01", role_id=2)
    login(client, "user01")
    r = client.get(f"/lab5/users/{uid}/edit/")
    assert "name=\"role_id\"" in r.text
    assert "disabled" in r.text


def test_admin_can_create_user(client, app):
    seed_user(app, "admin01", role_id=1)
    login(client, "admin01")
    r = client.post(
        "/lab5/users/create/",
        data={
            "login": "newusr",
            "password": "Valid123!",
            "last_name": "Новиков",
            "first_name": "Николай",
            "middle_name": "Н.",
            "role_id": "2",
        },
        follow_redirects=True,
    )
    assert "Пользователь успешно создан." in r.text


def test_user_cannot_delete(client, app):
    seed_user(app, "admin01", role_id=1)
    user_id = seed_user(app, "user01", role_id=2)
    login(client, "user01")
    r = client.post(f"/lab5/users/{user_id}/delete/", follow_redirects=True)
    assert "У вас недостаточно прав" in r.text


def test_visit_logs_collect_and_show_for_admin(client, app):
    seed_user(app, "admin01", role_id=1)
    login(client, "admin01")
    client.get("/lab5/")
    client.get("/lab5/login/")
    r = client.get("/lab5/visits/")
    assert "Журнал посещений" in r.text
    assert "/lab5/" in r.text


def test_visit_logs_for_user_only_own_records(client, app):
    seed_user(app, "admin01", role_id=1)
    seed_user(app, "user01", role_id=2)
    login(client, "admin01")
    client.get("/lab5/")
    client.get("/lab5/logout/")
    login(client, "user01")
    client.get("/lab5/change-password/")
    r = client.get("/lab5/visits/")
    assert "/lab5/change-password/" in r.text
    assert "/lab5/users/create/" not in r.text


def test_reports_pages_and_users_open(client, app):
    seed_user(app, "admin01", role_id=1)
    login(client, "admin01")
    client.get("/lab5/")
    rp = client.get("/lab5/visits/pages/")
    ru = client.get("/lab5/visits/users/")
    assert "Количество посещений" in rp.text
    assert "Количество посещений" in ru.text


def test_csv_export_works(client, app):
    seed_user(app, "admin01", role_id=1)
    login(client, "admin01")
    client.get("/lab5/")
    r = client.get("/lab5/visits/pages/export/")
    assert r.status_code == 200
    assert "text/csv" in r.headers.get("Content-Type", "")
    assert "Страница" in r.text


def test_logs_pagination(client, app):
    seed_user(app, "admin01", role_id=1)
    login(client, "admin01")
    for _ in range(15):
        client.get("/lab5/")
    r1 = client.get("/lab5/visits/?page=1")
    r2 = client.get("/lab5/visits/?page=2")
    assert "Страница 1 из" in r1.text
    assert "Страница 2 из" in r2.text
