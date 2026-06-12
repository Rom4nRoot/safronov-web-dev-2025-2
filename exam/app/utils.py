import bleach
import markdown as md


ALLOWED_TAGS = [
    'p', 'br', 'strong', 'em', 'u', 's', 'blockquote', 'code', 'pre',
    'h1', 'h2', 'h3', 'h4', 'h5', 'h6', 'ul', 'ol', 'li', 'a', 'hr',
]

ALLOWED_ATTRIBUTES = {
    'a': ['href', 'title', 'rel'],
}


def sanitize_markdown(text):
    if not text:
        return ''
    return bleach.clean(text.strip(), tags=[], attributes={}, strip=True)


def render_markdown(text):
    if not text:
        return ''
    html = md.markdown(
        text,
        extensions=['extra', 'nl2br', 'sane_lists'],
    )
    return bleach.clean(
        html,
        tags=ALLOWED_TAGS,
        attributes=ALLOWED_ATTRIBUTES,
        strip=True,
    )
