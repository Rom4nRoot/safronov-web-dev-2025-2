from app.models import db, Review
from sqlalchemy import select


def login(client, login, password):
    return client.post('/auth/login', data={'login': login, 'password': password}, follow_redirects=True)


def test_show_displays_last_five_reviews(client, course_with_reviews):
    course = course_with_reviews['course']
    response = client.get(f'/courses/{course.id}')
    html = response.data.decode('utf-8')

    assert response.status_code == 200
    assert 'Отзывы' in html
    assert 'Рекомендую' in html
    assert 'Отличный курс' not in html


def test_reviews_page_pagination(client, course_with_reviews):
    course = course_with_reviews['course']
    response = client.get(f'/courses/{course.id}/reviews?per_page=2&page=2')
    html = response.data.decode('utf-8')

    assert response.status_code == 200
    assert 'page=1' in html
    assert 'page=3' in html
    assert 'sort=newest' in html or 'sort=' not in html


def test_reviews_sort_positive(client, course_with_reviews):
    course = course_with_reviews['course']
    response = client.get(f'/courses/{course.id}/reviews?sort=positive')
    html = response.data.decode('utf-8')

    assert response.status_code == 200
    pos = html.find('Отличный курс')
    neg = html.find('Сложно для новичков')
    assert pos != -1 and neg != -1
    assert pos < neg


def test_reviews_sort_negative(client, course_with_reviews):
    course = course_with_reviews['course']
    response = client.get(f'/courses/{course.id}/reviews?sort=negative')
    html = response.data.decode('utf-8')

    assert response.status_code == 200
    neg = html.find('Сложно для новичков')
    pos = html.find('Отличный курс')
    assert neg != -1 and pos != -1
    assert neg < pos


def test_create_review_updates_course_rating(client, course_with_reviews):
    course = course_with_reviews['course']
    reviewer = course_with_reviews['reviewer']

    login(client, reviewer.login, 'review123')
    response = client.post(
        f'/courses/{course.id}/reviews/create',
        data={'rating': '4', 'text': 'Мой новый отзыв'},
        follow_redirects=True,
    )

    assert response.status_code == 200
    assert 'Мой новый отзыв' in response.data.decode('utf-8')

    db.session.refresh(course)
    assert course.rating_num == 7
    assert course.rating_sum == 24


def test_user_sees_own_review_instead_of_form(client, course_with_reviews):
    course = course_with_reviews['course']
    reviewer = course_with_reviews['reviewer']

    login(client, reviewer.login, 'review123')
    client.post(
        f'/courses/{course.id}/reviews/create',
        data={'rating': '5', 'text': 'Единственный отзыв студента'},
        follow_redirects=True,
    )

    response = client.get(f'/courses/{course.id}')
    html = response.data.decode('utf-8')

    assert 'Единственный отзыв студента' in html
    assert 'Оставить отзыв' not in html


def test_create_review_requires_login(client, course_with_reviews):
    course = course_with_reviews['course']
    response = client.post(
        f'/courses/{course.id}/reviews/create',
        data={'rating': '5', 'text': 'Анонимный отзыв'},
    )

    assert response.status_code == 302
    count = db.session.execute(
        select(Review).filter_by(text='Анонимный отзыв')
    ).scalars().all()
    assert len(count) == 0


def test_all_reviews_link(client, course_with_reviews):
    course = course_with_reviews['course']
    response = client.get(f'/courses/{course.id}')
    html = response.data.decode('utf-8')

    assert f'/courses/{course.id}/reviews' in html
