"""Заполнение БД тестовыми данными: python seed_db.py"""

from datetime import datetime, timedelta

from app import create_app
from app.models import db, User, Category, Course, Review, Image

app = create_app()


def seed():
    with app.app_context():
        if db.session.execute(db.select(User).filter_by(login='reviewer')).scalar():
            print('БД уже заполнена.')
            return

        for name in ('Программирование', 'Математика', 'Языкознание'):
            if not db.session.execute(db.select(Category).filter_by(name=name)).scalar():
                db.session.add(Category(name=name))

        author = User(first_name='Иван', last_name='Иванов', login='author')
        author.set_password('author')
        reviewer = User(first_name='Мария', last_name='Сидорова', login='reviewer')
        reviewer.set_password('review123')
        db.session.add_all([author, reviewer])
        db.session.flush()

        image = Image(
            id='seed-bg-1',
            file_name='course.jpg',
            mime_type='image/jpeg',
            md5_hash='seedhash0001',
        )
        db.session.add(image)
        db.session.flush()

        category = db.session.execute(
            db.select(Category).filter_by(name='Программирование')
        ).scalar()
        course = Course(
            name='Веб-разработка на Python',
            short_desc='Основы Flask и работы с БД.',
            full_desc='Практический курс по созданию веб-приложений на Flask.',
            category_id=category.id,
            author_id=author.id,
            background_image_id=image.id,
        )
        db.session.add(course)
        db.session.flush()

        samples = [
            (author, 5, 'Отличная подача материала'),
        ]
        base = datetime.now() - timedelta(days=2)
        for index, (user, rating, text) in enumerate(samples):
            review = Review(
                user_id=user.id,
                course_id=course.id,
                rating=rating,
                text=text,
                created_at=base + timedelta(hours=index),
            )
            db.session.add(review)
            course.rating_sum += rating
            course.rating_num += 1

        db.session.commit()
        print('Готово. Логин: reviewer, пароль: review123')
        print(f'Курс для отзывов: /courses/{course.id}')


if __name__ == '__main__':
    seed()
