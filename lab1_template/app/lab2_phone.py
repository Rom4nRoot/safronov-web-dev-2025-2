ERR_BAD_CHARS = (
    "Недопустимый ввод. В номере телефона встречаются недопустимые символы."
)
ERR_BAD_DIGITS = "Недопустимый ввод. Неверное количество цифр."

_ALLOWED = set("0123456789 +()-.")


def _to_formatted_eight(raw, digits):
    if len(digits) == 11:
        if digits[0] == "8":
            n = digits
        else:
            n = "8" + digits[1:]
    else:
        n = "8" + digits
    return f"{n[0]}-{n[1:4]}-{n[4:7]}-{n[7:9]}-{n[9:11]}"


def validate_phone(raw):
    if raw is None:
        raw = ""
    s = str(raw)
    for ch in s:
        if ch not in _ALLOWED:
            return False, ERR_BAD_CHARS, None
    trimmed = s.lstrip()
    need_eleven = trimmed.startswith("+7") or trimmed.startswith("8")
    digits = "".join(c for c in s if c.isdigit())
    if need_eleven:
        if len(digits) != 11:
            return False, ERR_BAD_DIGITS, None
    else:
        if len(digits) != 10:
            return False, ERR_BAD_DIGITS, None
    return True, None, _to_formatted_eight(s, digits)
