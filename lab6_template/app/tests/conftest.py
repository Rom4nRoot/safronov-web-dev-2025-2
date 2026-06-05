from datetime import datetime, timedelta
import pytest

from app import create_app
from app.models import db, User, Category, Course, Review, Image


@pytest.fixture
def app():
    application = create_app({
        'TESTING': True,
        'SQLALCHEMY_DATABASE_URI': 'sqlite://',
        'SQLALCHEMY_ECHO': False,
        'SECRET_KEY': 'test-secret',
    })
    with application.app_context():
        db.create_all()
        yield application
        db.session.remove()
        db.drop_all()


@pytest.fixture
def client(app):
    return app.test_client()


@pytest.fixture
def course_with_reviews(app):
    category = Category(name='Программирование')
    author = User(
        first_name='Пётр',
        last_name='Петров',
        login='author',
    )
    author.set_password('author')
    reviewer = User(
        first_name='Анна',
        last_name='Смирнова',
        login='reviewer',
    )
    reviewer.set_password('review123')
    image = Image(
        id='img-test',
        file_name='test.jpg',
        mime_type='image/jpeg',
        md5_hash='abc123testhash',
    )
    db.session.add_all([category, author, reviewer, image])
    db.session.flush()

    course = Course(
        name='Тестовый курс',
        short_desc='Краткое описание',
        full_desc='Полное описание курса для тестов.',
        category_id=category.id,
        author_id=author.id,
        background_image_id=image.id,
        rating_sum=0,
        rating_num=0,
    )
    db.session.add(course)
    db.session.flush()

    base_time = datetime(2025, 5, 1, 12, 0, 0)
    reviews_data = [
        (5, 'Отличный курс', 0),
        (1, 'Сложно для новичков', 1),
        (4, 'Хорошая структура', 2),
        (3, 'Средне', 3),
        (2, 'Мало практики', 4),
        (5, 'Рекомендую', 5),
    ]
    for rating, text, offset in reviews_data:
        review = Review(
            rating=rating,
            text=text,
            course_id=course.id,
            user_id=author.id,
            created_at=base_time + timedelta(hours=offset),
        )
        db.session.add(review)
        course.rating_sum += rating
        course.rating_num += 1

    db.session.commit()
    return {
        'course': course,
        'reviewer': reviewer,
        'author': author,
        'category': category,
    }
