import os
from datetime import datetime
from typing import Optional

from flask import url_for
from flask_login import UserMixin
from sqlalchemy import (
    Column,
    ForeignKey,
    Integer,
    MetaData,
    String,
    Table,
    Text,
    UniqueConstraint,
    func,
)
from sqlalchemy.orm import DeclarativeBase, Mapped, mapped_column, relationship
from werkzeug.security import check_password_hash, generate_password_hash
from flask_sqlalchemy import SQLAlchemy


class Base(DeclarativeBase):
    metadata = MetaData(naming_convention={
        'ix': 'ix_%(column_0_label)s',
        'uq': 'uq_%(table_name)s_%(column_0_name)s',
        'ck': 'ck_%(table_name)s_%(constraint_name)s',
        'fk': 'fk_%(table_name)s_%(column_0_name)s_%(referred_table_name)s',
        'pk': 'pk_%(table_name)s',
    })


db = SQLAlchemy(model_class=Base)

book_genres = Table(
    'book_genres',
    Base.metadata,
    Column('book_id', Integer, ForeignKey('books.id', ondelete='CASCADE'), primary_key=True),
    Column('genre_id', Integer, ForeignKey('genres.id', ondelete='CASCADE'), primary_key=True),
)

collection_books = Table(
    'collection_books',
    Base.metadata,
    Column('collection_id', Integer, ForeignKey('collections.id', ondelete='CASCADE'), primary_key=True),
    Column('book_id', Integer, ForeignKey('books.id', ondelete='CASCADE'), primary_key=True),
)


class Role(Base):
    __tablename__ = 'roles'

    id: Mapped[int] = mapped_column(primary_key=True)
    name: Mapped[str] = mapped_column(String(100), nullable=False)
    description: Mapped[str] = mapped_column(Text, nullable=False)

    users: Mapped[list['User']] = relationship(back_populates='role')

    def __repr__(self):
        return f'<Role {self.name!r}>'


class User(Base, UserMixin):
    __tablename__ = 'users'

    id: Mapped[int] = mapped_column(primary_key=True)
    login: Mapped[str] = mapped_column(String(100), unique=True, nullable=False)
    password_hash: Mapped[str] = mapped_column(String(200), nullable=False)
    last_name: Mapped[str] = mapped_column(String(100), nullable=False)
    first_name: Mapped[str] = mapped_column(String(100), nullable=False)
    middle_name: Mapped[Optional[str]] = mapped_column(String(100))
    role_id: Mapped[int] = mapped_column(ForeignKey('roles.id'), nullable=False)

    role: Mapped['Role'] = relationship(back_populates='users', lazy='joined')
    reviews: Mapped[list['Review']] = relationship(back_populates='user')
    collections: Mapped[list['Collection']] = relationship(back_populates='user')

    def set_password(self, password):
        self.password_hash = generate_password_hash(password)

    def check_password(self, password):
        return check_password_hash(self.password_hash, password)

    @property
    def full_name(self):
        parts = [self.last_name, self.first_name]
        if self.middle_name:
            parts.append(self.middle_name)
        return ' '.join(parts)

    def has_role(self, *role_names):
        return self.role.name in role_names

    def __repr__(self):
        return f'<User {self.login!r}>'


class Genre(Base):
    __tablename__ = 'genres'

    id: Mapped[int] = mapped_column(primary_key=True)
    name: Mapped[str] = mapped_column(String(100), unique=True, nullable=False)

    books: Mapped[list['Book']] = relationship(
        secondary=book_genres,
        back_populates='genres',
    )

    def __repr__(self):
        return f'<Genre {self.name!r}>'


class Book(Base):
    __tablename__ = 'books'

    id: Mapped[int] = mapped_column(primary_key=True)
    title: Mapped[str] = mapped_column(String(255), nullable=False)
    short_description: Mapped[str] = mapped_column(Text, nullable=False)
    year: Mapped[int] = mapped_column(Integer, nullable=False)
    publisher: Mapped[str] = mapped_column(String(255), nullable=False)
    author: Mapped[str] = mapped_column(String(255), nullable=False)
    pages: Mapped[int] = mapped_column(Integer, nullable=False)

    genres: Mapped[list['Genre']] = relationship(
        secondary=book_genres,
        back_populates='books',
        lazy='joined',
    )
    cover: Mapped[Optional['Cover']] = relationship(
        back_populates='book',
        cascade='all, delete-orphan',
        uselist=False,
    )
    reviews: Mapped[list['Review']] = relationship(
        back_populates='book',
        cascade='all, delete-orphan',
        order_by='Review.created_at.desc()',
    )
    collections: Mapped[list['Collection']] = relationship(
        secondary=collection_books,
        back_populates='books',
    )

    @property
    def average_rating(self):
        if not self.reviews:
            return None
        return sum(r.rating for r in self.reviews) / len(self.reviews)

    @property
    def reviews_count(self):
        return len(self.reviews)

    def __repr__(self):
        return f'<Book {self.title!r}>'


class Cover(Base):
    __tablename__ = 'covers'

    id: Mapped[int] = mapped_column(primary_key=True)
    filename: Mapped[str] = mapped_column(String(255), nullable=False)
    mime_type: Mapped[str] = mapped_column(String(100), nullable=False)
    md5_hash: Mapped[str] = mapped_column(String(32), nullable=False)
    book_id: Mapped[int] = mapped_column(
        ForeignKey('books.id', ondelete='CASCADE'),
        unique=True,
        nullable=False,
    )

    book: Mapped['Book'] = relationship(back_populates='cover')

    @property
    def storage_filename(self):
        _, ext = os.path.splitext(self.filename)
        return f'{self.id}{ext}'

    @property
    def url(self):
        return url_for('main.cover', cover_id=self.id)

    def __repr__(self):
        return f'<Cover {self.id}>'


class Review(Base):
    __tablename__ = 'reviews'
    __table_args__ = (
        UniqueConstraint('book_id', 'user_id', name='uq_reviews_book_user'),
    )

    id: Mapped[int] = mapped_column(primary_key=True)
    book_id: Mapped[int] = mapped_column(
        ForeignKey('books.id', ondelete='CASCADE'),
        nullable=False,
    )
    user_id: Mapped[int] = mapped_column(
        ForeignKey('users.id', ondelete='CASCADE'),
        nullable=False,
    )
    rating: Mapped[int] = mapped_column(Integer, nullable=False)
    text: Mapped[str] = mapped_column(Text, nullable=False)
    created_at: Mapped[datetime] = mapped_column(
        default=datetime.utcnow,
        server_default=func.now(),
        nullable=False,
    )

    book: Mapped['Book'] = relationship(back_populates='reviews')
    user: Mapped['User'] = relationship(back_populates='reviews')

    def __repr__(self):
        return f'<Review {self.id}>'


class Collection(Base):
    __tablename__ = 'collections'

    id: Mapped[int] = mapped_column(primary_key=True)
    name: Mapped[str] = mapped_column(String(255), nullable=False)
    user_id: Mapped[int] = mapped_column(
        ForeignKey('users.id', ondelete='CASCADE'),
        nullable=False,
    )

    user: Mapped['User'] = relationship(back_populates='collections')
    books: Mapped[list['Book']] = relationship(
        secondary=collection_books,
        back_populates='collections',
    )

    @property
    def books_count(self):
        return len(self.books)

    def __repr__(self):
        return f'<Collection {self.name!r}>'
