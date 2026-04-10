import pytest

from lab2_bp import COOKIE_NAME
from lab2_phone import ERR_BAD_CHARS, ERR_BAD_DIGITS, validate_phone


def test_url_params_show_all(client):
    r = client.get("/lab2/url-params/?x=1&y=два&z=3")
    assert r.status_code == 200
    assert "x" in r.text and "1" in r.text
    assert "y" in r.text and "два" in r.text
    assert "z" in r.text


def test_url_params_repeated_keys(client):
    r = client.get("/lab2/url-params/?k=a&k=b")
    assert r.status_code == 200
    assert r.text.count("k") >= 2
    assert "a" in r.text and "b" in r.text


def test_headers_page_lists_host(client):
    r = client.get("/lab2/headers/")
    assert r.status_code == 200
    assert "Host" in r.text


def test_headers_contains_user_agent(client):
    r = client.get(
        "/lab2/headers/",
        headers={"User-Agent": "TestAgent/1"},
    )
    assert r.status_code == 200
    assert "User-Agent" in r.text
    assert "TestAgent" in r.text


def test_cookie_sets_on_first_visit(client):
    r = client.get("/lab2/cookies/")
    assert r.status_code == 200
    assert "Cookie установлена" in r.text
    assert COOKIE_NAME in r.headers.get("Set-Cookie", "")


def test_cookie_deletes_on_second_visit(client):
    client.get("/lab2/cookies/")
    r = client.get("/lab2/cookies/")
    assert r.status_code == 200
    assert "Cookie удалена" in r.text


def test_cookie_sets_again_third_visit(client):
    client.get("/lab2/cookies/")
    client.get("/lab2/cookies/")
    r = client.get("/lab2/cookies/")
    assert "Cookie установлена" in r.text


def test_form_params_post_shows_fields(client):
    r = client.post(
        "/lab2/form-params/",
        data={"name": "Иван", "city": "Тверь"},
    )
    assert r.status_code == 200
    assert "Иван" in r.text
    assert "Тверь" in r.text
    assert "name" in r.text.lower() or "Имя" in r.text


def test_phone_valid_plus7_example(client):
    r = client.post("/lab2/phone/", data={"phone": "+7 (123) 456-75-90"})
    assert r.status_code == 200
    assert "8-123-456-75-90" in r.text
    assert "is-invalid" not in r.text


def test_phone_valid_8_format(client):
    r = client.post("/lab2/phone/", data={"phone": "8(123)4567590"})
    assert r.status_code == 200
    assert "8-123-456-75-90" in r.text


def test_phone_valid_ten_digits(client):
    r = client.post("/lab2/phone/", data={"phone": "123.456.75.90"})
    assert r.status_code == 200
    assert "8-123-456-75-90" in r.text


def test_phone_invalid_chars_shows_message_and_classes(client):
    r = client.post("/lab2/phone/", data={"phone": "123abc4567890"})
    assert r.status_code == 200
    assert ERR_BAD_CHARS in r.text
    assert "is-invalid" in r.text
    assert "invalid-feedback" in r.text


def test_phone_wrong_digit_count_eleven_expected(client):
    r = client.post("/lab2/phone/", data={"phone": "+7 123"})
    assert r.status_code == 200
    assert ERR_BAD_DIGITS in r.text
    assert "is-invalid" in r.text


def test_phone_wrong_digit_count_ten_expected(client):
    r = client.post("/lab2/phone/", data={"phone": "8123456789"})
    assert r.status_code == 200
    assert ERR_BAD_DIGITS in r.text


def test_phone_spaces_only_invalid_digits(client):
    r = client.post("/lab2/phone/", data={"phone": "   "})
    assert r.status_code == 200
    assert ERR_BAD_DIGITS in r.text


@pytest.mark.parametrize(
    "value,ok,expected",
    [
        ("+7 (999) 111-22-33", True, "8-999-111-22-33"),
        ("8 999 1112233", True, "8-999-111-22-33"),
        ("9991112233", True, "8-999-111-22-33"),
        ("+7(999)1112233", True, "8-999-111-22-33"),
        ("9 (999) 111-22-33", False, None),
        ("+7 999 111 22", False, None),
        ("999-11-22", False, None),
    ],
)
def test_validate_phone_table(value, ok, expected):
    success, err, fmt = validate_phone(value)
    if ok:
        assert success and fmt == expected
    else:
        assert not success and err in (ERR_BAD_CHARS, ERR_BAD_DIGITS)
