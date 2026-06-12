from flask import Blueprint, render_template, request, flash, redirect, url_for, abort
from flask_login import login_required, current_user

from app.books import ROLE_USER
from app.decorators import role_required
from app.models import db
from app.repositories import BookRepository, CollectionRepository

book_repository = BookRepository(db)
collection_repository = CollectionRepository(db)

bp = Blueprint('collections', __name__, url_prefix='/collections')


@bp.route('/')
@role_required(ROLE_USER)
def index():
    collections = collection_repository.get_user_collections(current_user.id)
    return render_template('collections/index.html', collections=collections)


@bp.route('/create', methods=['POST'])
@role_required(ROLE_USER)
def create():
    name = request.form.get('name', '').strip()
    if not name:
        flash(
            'При сохранении данных возникла ошибка. Проверьте корректность введённых данных.',
            'danger',
        )
        return redirect(url_for('collections.index'))

    try:
        collection_repository.create_collection(name, current_user.id)
    except Exception:
        flash(
            'При сохранении данных возникла ошибка. Проверьте корректность введённых данных.',
            'danger',
        )
        return redirect(url_for('collections.index'))

    flash('Подборка успешно добавлена.', 'success')
    return redirect(url_for('collections.index'))


@bp.route('/<int:collection_id>')
@role_required(ROLE_USER)
def show(collection_id):
    collection = collection_repository.get_collection_by_id(collection_id, current_user.id)
    if collection is None:
        abort(404)
    return render_template('collections/show.html', collection=collection)


@bp.route('/<int:collection_id>/add-book', methods=['POST'])
@role_required(ROLE_USER)
def add_book(collection_id):
    book_id = request.form.get('book_id')
    collection = collection_repository.get_collection_by_id(collection_id, current_user.id)
    if collection is None or not book_id:
        abort(404)

    book = book_repository.get_book_by_id(int(book_id))
    if book is None:
        abort(404)

    try:
        collection_repository.add_book_to_collection(collection, book)
    except Exception:
        flash(
            'При сохранении данных возникла ошибка. Проверьте корректность введённых данных.',
            'danger',
        )
        return redirect(url_for('books.show', book_id=book.id))

    flash('Книга успешно добавлена в подборку.', 'success')
    return redirect(url_for('books.show', book_id=book.id))
