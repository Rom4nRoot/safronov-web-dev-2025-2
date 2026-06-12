import io
import os

from app import create_app
from app.models import db, Role, User, Genre, Book, Cover, Review, Collection

MINIMAL_PNG = (
    b'\x89PNG\r\n\x1a\n\x00\x00\x00\rIHDR\x00\x00\x00\x01\x00\x00\x00\x01'
    b'\x08\x02\x00\x00\x00\x90wS\xde\x00\x00\x00\x0cIDATx\x9cc\xf8\x0f'
    b'\x00\x00\x01\x01\x00\x05\x18\xd8N\x00\x00\x00\x00IEND\xaeB`\x82'
)

ROLES = [
    ('administrator', 'Администратор', 'Суперпользователь с полным доступом к системе'),
    ('moderator', 'Модератор', 'Может редактировать книги и модерировать рецензии'),
    ('user', 'Пользователь', 'Может оставлять рецензии и создавать подборки'),
]

USERS = [
    ('admin', 'admin123', 'Сафронов', 'Роман', 'Владимирович', 'administrator'),
    ('moderator', 'mod123', 'Иванов', 'Иван', 'Иванович', 'moderator'),
    ('reader', 'reader123', 'Петров', 'Пётр', 'Петрович', 'user'),
]

GENRES = [
    'Роман', 'Фантастика', 'Детектив', 'Научная литература',
    'История', 'Поэзия', 'Приключения', 'Классика',
]

BOOKS = [
    {
        'title': 'Преступление и наказание',
        'short_description': '**Роман** о студенте Родионе Раскольникове и его моральных терзаниях.',
        'year': 1866,
        'publisher': 'Русский вестник',
        'author': 'Фёдор Достоевский',
        'pages': 671,
        'genres': ['Роман', 'Классика'],
    },
    {
        'title': 'Мастер и Маргарита',
        'short_description': 'Философский роман с элементами *фантастики* и сатиры.',
        'year': 1967,
        'publisher': 'Москва',
        'author': 'Михаил Булгаков',
        'pages': 480,
        'genres': ['Роман', 'Фантастика', 'Классика'],
    },
    {
        'title': '1984',
        'short_description': 'Антиутопический роман о тоталитарном обществе будущего.',
        'year': 1949,
        'publisher': 'Secker & Warburg',
        'author': 'Джордж Оруэлл',
        'pages': 328,
        'genres': ['Фантастика', 'Классика'],
    },
    {
        'title': 'Убийство в Восточном экспрессе',
        'short_description': 'Классический детектив с участием Эркюля Пуаро.',
        'year': 1934,
        'publisher': 'Collins Crime Club',
        'author': 'Агата Кристи',
        'pages': 256,
        'genres': ['Детектив'],
    },
    {
        'title': 'Краткая история времени',
        'short_description': 'Популярное изложение современной **космологии** и физики.',
        'year': 1988,
        'publisher': 'Bantam Books',
        'author': 'Стивен Хокинг',
        'pages': 256,
        'genres': ['Научная литература'],
    },
    {
        'title': 'Три мушкетёра',
        'short_description': 'Приключенческий роман о дружбе и чести.',
        'year': 1844,
        'publisher': 'Le Siècle',
        'author': 'Александр Дюма',
        'pages': 704,
        'genres': ['Приключения', 'Классика'],
    },
    {
        'title': 'Евгений Онегин',
        'short_description': 'Роман в стихах — одно из величайших произведений русской литературы.',
        'year': 1833,
        'publisher': 'Современник',
        'author': 'Александр Пушкин',
        'pages': 224,
        'genres': ['Поэзия', 'Классика'],
    },
    {
        'title': 'Дюна',
        'short_description': 'Эпическая научно-фантастическая сага о пустынной планете Арракис.',
        'year': 1965,
        'publisher': 'Chilton Books',
        'author': 'Фрэнк Герберт',
        'pages': 412,
        'genres': ['Фантастика'],
    },
    {
        'title': 'История государства Российского',
        'short_description': 'Фундаментальный труд по истории России.',
        'year': 1768,
        'publisher': 'Типография Сената',
        'author': 'Николай Карамзин',
        'pages': 1200,
        'genres': ['История'],
    },
    {
        'title': 'Шерлок Холмс: Этюд в багровых тонах',
        'short_description': 'Первое появление великого детектива Шерлока Холмса.',
        'year': 1887,
        'publisher': 'Ward Lock & Co',
        'author': 'Артур Конан Дойл',
        'pages': 176,
        'genres': ['Детектив', 'Классика'],
    },
    {
        'title': 'Солярис',
        'short_description': 'Философская фантастика о контакте с разумным океаном.',
        'year': 1961,
        'publisher': 'MON',
        'author': 'Станислав Лем',
        'pages': 224,
        'genres': ['Фантастика'],
    },
]


def seed():
    app = create_app()
    with app.app_context():
        db.drop_all()
        db.create_all()

        roles = {}
        for name, title, description in ROLES:
            role = Role(name=name, description=f'{title}. {description}')
            db.session.add(role)
            roles[name] = role
        db.session.flush()

        users = {}
        for login, password, last_name, first_name, middle_name, role_name in USERS:
            user = User(
                login=login,
                last_name=last_name,
                first_name=first_name,
                middle_name=middle_name,
                role_id=roles[role_name].id,
            )
            user.set_password(password)
            db.session.add(user)
            users[login] = user
        db.session.flush()

        genre_map = {}
        for name in GENRES:
            genre = Genre(name=name)
            db.session.add(genre)
            genre_map[name] = genre
        db.session.flush()

        upload_folder = app.config['UPLOAD_FOLDER']
        os.makedirs(upload_folder, exist_ok=True)

        for book_data in BOOKS:
            book = Book(
                title=book_data['title'],
                short_description=book_data['short_description'],
                year=book_data['year'],
                publisher=book_data['publisher'],
                author=book_data['author'],
                pages=book_data['pages'],
            )
            book.genres = [genre_map[g] for g in book_data['genres']]
            db.session.add(book)
            db.session.flush()

            cover = Cover(
                filename='cover.png',
                mime_type='image/png',
                md5_hash=f'seed-{book.id}',
                book_id=book.id,
            )
            db.session.add(cover)
            db.session.flush()

            cover_path = os.path.join(upload_folder, cover.storage_filename)
            with open(cover_path, 'wb') as f:
                f.write(MINIMAL_PNG)

        review = Review(
            book_id=1,
            user_id=users['reader'].id,
            rating=5,
            text='Великолепное произведение! **Рекомендую** всем.',
        )
        db.session.add(review)

        collection = Collection(name='Любимые книги', user_id=users['reader'].id)
        db.session.add(collection)
        db.session.flush()
        collection.books.append(db.session.get(Book, 1))
        collection.books.append(db.session.get(Book, 2))

        db.session.commit()
        print('База данных успешно инициализирована.')
        print('Пользователи:')
        print('  admin / admin123 (администратор)')
        print('  moderator / mod123 (модератор)')
        print('  reader / reader123 (пользователь)')


if __name__ == '__main__':
    seed()
