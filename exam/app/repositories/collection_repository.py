from sqlalchemy.orm import joinedload

from app.models import Book, Collection, collection_books


class CollectionRepository:
    def __init__(self, db):
        self.db = db

    def get_user_collections(self, user_id):
        return self.db.session.execute(
            self.db.select(Collection)
            .options(joinedload(Collection.books))
            .filter_by(user_id=user_id)
            .order_by(Collection.name)
        ).unique().scalars().all()

    def get_collection_by_id(self, collection_id, user_id):
        return self.db.session.execute(
            self.db.select(Collection)
            .options(
                joinedload(Collection.books).joinedload(Book.genres),
                joinedload(Collection.books).joinedload(Book.cover),
            )
            .filter_by(id=collection_id, user_id=user_id)
        ).unique().scalar_one_or_none()

    def create_collection(self, name, user_id):
        collection = Collection(name=name, user_id=user_id)
        try:
            self.db.session.add(collection)
            self.db.session.commit()
        except Exception as e:
            self.db.session.rollback()
            raise e
        return collection

    def add_book_to_collection(self, collection, book):
        if book not in collection.books:
            try:
                collection.books.append(book)
                self.db.session.commit()
            except Exception as e:
                self.db.session.rollback()
                raise e
        return collection

    def get_user_collections_for_book(self, user_id, book_id):
        return self.db.session.execute(
            self.db.select(Collection)
            .join(collection_books, Collection.id == collection_books.c.collection_id)
            .filter(
                Collection.user_id == user_id,
                collection_books.c.book_id == book_id,
            )
        ).scalars().all()
