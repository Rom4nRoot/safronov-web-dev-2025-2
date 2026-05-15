import sqlite3

import pytest
from werkzeug.security import generate_password_hash


@pytest.fixture(autouse=True)
def reset_lab4_db(app):
    db = sqlite3.connect(app.config["LAB4_DATABASE"])
    db.execute("DELETE FROM users")
    db.execute("DELETE FROM roles")
    db.execute(
        "INSERT INTO roles (id, name, description) VALUES (?, ?, ?)",
        (1, "Администратор", "Полный доступ"),
    )
    db.execute(
        "INSERT INTO roles (id, name, description) VALUES (?, ?, ?)",
        (2, "Оператор", "Работа с записями"),
    )
    db.commit()
    db.close()


def seed_user(
    app,
    *,
    login="user01",
    password="Qwerty12!",
    last_name="Иванов",
    first_name="Иван",
    middle_name="Иванович",
    role_id=1,
):
    db = sqlite3.connect(app.config["LAB4_DATABASE"])
    db.execute(
        """
        INSERT INTO users (login, password_hash, last_name, first_name, middle_name, role_id)
        VALUES (?, ?, ?, ?, ?, ?)
        """,
        (login, generate_password_hash(password), last_name, first_name, middle_name, role_id),
    )
    db.commit()
    user_id = db.execute("SELECT id FROM users WHERE login = ?", (login,)).fetchone()[0]
    db.close()
    return user_id


def login(client, user_login="user01", password="Qwerty12!"):
    return client.post(
        "/lab4/login/",
        data={"login": user_login, "password": password},
        follow_redirects=True,
    )


def test_users_list_visible_for_guests(client, app):
    seed_user(app)
    r = client.get("/lab4/")
    assert r.status_code == 200
    assert "Пользователи" in r.text
    assert "Просмотр" in r.text
    assert "Создание пользователя" not in r.text


def test_login_success_and_links_for_authenticated(client, app):
    seed_user(app)
    r = login(client)
    assert "успешно вошли" in r.text.lower()
    home = client.get("/lab4/")
    assert "Создание пользователя" in home.text
    assert "Редактирование" in home.text
    assert "Удаление" in home.text
    assert "Изменить пароль" in home.text


def test_user_view_available_for_guest(client, app):
    user_id = seed_user(app)
    r = client.get(f"/lab4/users/{user_id}/")
    assert r.status_code == 200
    assert "Идентификатор" in r.text
    assert "Иванов" in r.text


def test_create_requires_auth(client):
    r = client.get("/lab4/users/create/", follow_redirects=False)
    assert r.status_code == 302
    assert "/lab4/login/" in r.headers["Location"]


def test_create_user_success(client, app):
    seed_user(app)
    login(client)
    r = client.post(
        "/lab4/users/create/",
        data={
            "login": "newuser",
            "password": "Valid123!",
            "last_name": "Петров",
            "first_name": "Петр",
            "middle_name": "Петрович",
            "role_id": "2",
        },
        follow_redirects=True,
    )
    assert "Пользователь успешно создан" in r.text
    assert "Петров Петр Петрович" in r.text


def test_create_user_validation_errors(client, app):
    seed_user(app)
    login(client)
    r = client.post(
        "/lab4/users/create/",
        data={
            "login": "ab",
            "password": "weak",
            "last_name": "",
            "first_name": "",
            "middle_name": "",
            "role_id": "",
        },
        follow_redirects=True,
    )
    assert "Проверьте корректность введённых данных" in r.text
    assert "is-invalid" in r.text


def test_edit_user_success(client, app):
    user_id = seed_user(app, login="edit01")
    seed_user(app)
    login(client)
    r = client.post(
        f"/lab4/users/{user_id}/edit/",
        data={
            "last_name": "Сидоров",
            "first_name": "Сидор",
            "middle_name": "Сидорович",
            "role_id": "2",
        },
        follow_redirects=True,
    )
    assert "Пользователь успешно обновлён" in r.text
    assert "Сидоров Сидор Сидорович" in r.text


def test_edit_form_has_no_login_and_password(client, app):
    user_id = seed_user(app)
    seed_user(app, login="user02")
    login(client)
    r = client.get(f"/lab4/users/{user_id}/edit/")
    assert r.status_code == 200
    assert "name=\"login\"" not in r.text
    assert "name=\"password\"" not in r.text


def test_delete_user_success(client, app):
    user_id = seed_user(app, login="delete01")
    seed_user(app)
    login(client)
    r = client.post(f"/lab4/users/{user_id}/delete/", follow_redirects=True)
    assert "Пользователь успешно удалён" in r.text
    assert "delete01" not in r.text


def test_change_password_success(client, app):
    seed_user(app)
    login(client)
    r = client.post(
        "/lab4/change-password/",
        data={
            "old_password": "Qwerty12!",
            "new_password": "NewPass123!",
            "new_password_confirm": "NewPass123!",
        },
        follow_redirects=True,
    )
    assert "Пароль успешно изменён" in r.text
    client.get("/lab4/logout/")
    relogin = client.post(
        "/lab4/login/",
        data={"login": "user01", "password": "NewPass123!"},
        follow_redirects=True,
    )
    assert "успешно вошли" in relogin.text.lower()


def test_change_password_validation(client, app):
    seed_user(app)
    login(client)
    r = client.post(
        "/lab4/change-password/",
        data={
            "old_password": "wrong",
            "new_password": "short",
            "new_password_confirm": "different",
        },
        follow_redirects=True,
    )
    assert "Проверьте корректность введённых данных" in r.text
    assert "Старый пароль введён неверно" in r.text
    assert "Пароли не совпадают" in r.text
