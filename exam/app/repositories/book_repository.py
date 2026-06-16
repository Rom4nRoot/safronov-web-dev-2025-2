from sqlalchemy.orm import joinedload

from app.models import Book, Review


class BookRepository:
    def __init__(self, db):
        self.db = db

    def _list_query(self):
        return (
            self.db.select(Book)
            .options(
                joinedload(Book.genres),
                joinedload(Book.cover),
                joinedload(Book.reviews),
            )
            .order_by(Book.year.desc(), Book.id.desc())
        )

    def get_pagination_info(self, per_page=10):
        return self.db.paginate(self._list_query(), per_page=per_page)

    def get_books(self, pagination=None):
        if pagination is not None:
            return pagination.items
        return self.db.session.execute(self._list_query()).unique().scalars().all()

    def get_book_by_id(self, book_id):
        return self.db.session.execute(
            self.db.select(Book)
            .options(
                joinedload(Book.genres),
                joinedload(Book.cover),
                joinedload(Book.reviews).joinedload(Review.user),
            )
            .filter_by(id=book_id)
        ).unique().scalar_one_or_none()

    def new_book(self):
        return Book(
            title='',
            short_description='',
            year=2024,
            publisher='',
            author='',
            pages=1,
        )

    def create_book(self, title, short_description, year, publisher, author, pages, genre_ids, commit=True):
        book = Book(
            title=title,
            short_description=short_description,
            year=year,
            publisher=publisher,
            author=author,
            pages=pages,
        )
        try:
            self.db.session.add(book)
            self.db.session.flush()
            self._set_genres(book, genre_ids)
            if commit:
                self.db.session.commit()
        except Exception as e:
            self.db.session.rollback()
            raise e
        return book

    def update_book(self, book, title, short_description, year, publisher, author, pages, genre_ids):
        try:
            book.title = title
            book.short_description = short_description
            book.year = year
            book.publisher = publisher
            book.author = author
            book.pages = pages
            self._set_genres(book, genre_ids)
            self.db.session.commit()
        except Exception as e:
            self.db.session.rollback()
            raise e
        return book

    def delete_book(self, book, cover_repository):
        cover = book.cover
        try:
            if cover is not None:
                cover_repository.delete_cover_file(cover)
            self.db.session.delete(book)
            self.db.session.commit()
        except Exception as e:
            self.db.session.rollback()
            raise e

    def _set_genres(self, book, genre_ids):
        from app.models import Genre
        genres = []
        if genre_ids:
            genres = self.db.session.execute(
                self.db.select(Genre).filter(Genre.id.in_(genre_ids))
            ).scalars().all()
        book.genres = genres
