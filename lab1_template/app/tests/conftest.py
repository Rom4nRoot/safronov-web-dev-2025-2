from datetime import datetime
import pytest
from flask import template_rendered
from contextlib import contextmanager
from app import app as application

@pytest.fixture
def app():
    return application

@pytest.fixture
def client(app):
    return app.test_client()

@pytest.fixture
@contextmanager
def captured_templates(app):
    recorded = []
    def record(sender, template, context, **extra):
        recorded.append((template, context))
    template_rendered.connect(record, app)
    try:
        yield recorded
    finally:
        template_rendered.disconnect(record, app)

@pytest.fixture
def posts_list():
    return [
        {
            'title': 'Заголовок тестового поста',
            'text': 'Полный текст поста для проверки отображения.',
            'author': 'Иванов Иван Иванович',
            'date': datetime(2025, 3, 10, 14, 30),
            'image_id': 'test-image.jpg',
            'comments': [
                {
                    'author': 'Комментатор Первый',
                    'text': 'Текст первого комментария.',
                    'replies': [
                        {
                            'author': 'Автор ответа',
                            'text': 'Текст ответа на комментарий.',
                        }
                    ],
                },
                {
                    'author': 'Комментатор Второй',
                    'text': 'Второй комментарий без ответов.',
                },
            ],
        }
    ]
