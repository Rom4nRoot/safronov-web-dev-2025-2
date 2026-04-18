def test_counter_grows_for_same_client(client):
    client.get("/lab3/counter/")
    r = client.get("/lab3/counter/")
    assert r.status_code == 200
    assert "<strong>2</strong>" in r.text


def test_counter_independent_per_client(app):
    c1 = app.test_client()
    c2 = app.test_client()
    c1.get("/lab3/counter/")
    c1.get("/lab3/counter/")
    c2.get("/lab3/counter/")
    r1 = c1.get("/lab3/counter/")
    r2 = c2.get("/lab3/counter/")
    assert "<strong>3</strong>" in r1.text
    assert "<strong>2</strong>" in r2.text


def test_login_success_redirect_home_and_flash(client):
    r = client.post(
        "/lab3/login/",
        data={"username": "user", "password": "qwerty"},
        follow_redirects=True,
    )
    assert r.status_code == 200
    assert "успешно вошли" in r.text.lower()


def test_login_fail_stays_with_error(client):
    r = client.post(
        "/lab3/login/",
        data={"username": "user", "password": "wrong"},
        follow_redirects=True,
    )
    assert r.status_code == 200
    assert "Неверно введённые" in r.text
    assert "Вход" in r.text


def test_secret_ok_when_logged_in(client):
    client.post(
        "/lab3/login/",
        data={"username": "user", "password": "qwerty"},
        follow_redirects=True,
    )
    r = client.get("/lab3/secret/")
    assert r.status_code == 200
    assert "Секретная" in r.text


def test_secret_redirects_guest_to_login_with_message(client):
    r = client.get("/lab3/secret/", follow_redirects=True)
    assert r.status_code == 200
    assert "аутентификации" in r.text


def test_login_with_next_goes_to_secret(client):
    r = client.post(
        "/lab3/login/",
        data={
            "username": "user",
            "password": "qwerty",
            "next": "/lab3/secret/",
        },
        follow_redirects=True,
    )
    assert r.status_code == 200
    assert "Секретная" in r.text
    assert "Добро пожаловать" in r.text


def test_secret_redirect_includes_next_query(client):
    r = client.get("/lab3/secret/", follow_redirects=False)
    assert r.status_code == 302
    loc = r.headers["Location"]
    assert "/lab3/login" in loc
    assert "secret" in loc.lower()


def test_remember_me_sets_remember_cookie(client):
    r = client.post(
        "/lab3/login/",
        data={"username": "user", "password": "qwerty", "remember": "on"},
        follow_redirects=False,
    )
    assert r.status_code == 302
    set_cookies = r.headers.getlist("Set-Cookie")
    joined = " ".join(set_cookies)
    assert "remember_token=" in joined


def test_remember_me_off_no_remember_cookie(client):
    r = client.post(
        "/lab3/login/",
        data={"username": "user", "password": "qwerty"},
        follow_redirects=False,
    )
    assert r.status_code == 302
    set_cookies = r.headers.getlist("Set-Cookie")
    joined = " ".join(set_cookies)
    assert "remember_token=" not in joined


def test_navbar_guest_no_secret_link(client):
    r = client.get("/lab3/")
    assert r.status_code == 200
    assert "/lab3/secret" not in r.text


def test_navbar_user_sees_secret_and_logout(client):
    client.post(
        "/lab3/login/",
        data={"username": "user", "password": "qwerty"},
        follow_redirects=True,
    )
    r = client.get("/lab3/")
    assert "/lab3/secret" in r.text
    assert "/lab3/logout" in r.text


def test_navbar_guest_has_login_not_logout(client):
    r = client.get("/lab3/")
    assert 'href="/lab3/login/' in r.text or "/lab3/login/" in r.text
    assert "/lab3/logout" not in r.text


def test_navbar_user_no_login_link(client):
    client.post(
        "/lab3/login/",
        data={"username": "user", "password": "qwerty"},
        follow_redirects=True,
    )
    r = client.get("/lab3/")
    assert 'href="/lab3/login/' not in r.text
