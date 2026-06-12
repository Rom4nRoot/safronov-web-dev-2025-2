from flask import Blueprint, render_template, request, flash, redirect, url_for, abort
from flask_login import login_required, current_user

from app.decorators import role_required
from app.models import db
from app.repositories import (
    BookRepository,
    GenreRepository,
    CoverRepository,
    ReviewRepository,
    CollectionRepository,
)
from app.utils import sanitize_markdown, render_markdown

book_repository = BookRepository(db)
genre_repository = GenreRepository(db)
cover_repository = CoverRepository(db)
review_repository = ReviewRepository(db)
collection_repository = CollectionRepository(db)

bp = Blueprint('books', __name__, url_prefix='/books')

BOOK_PARAMS = [
    'title', 'short_description', 'year', 'publisher', 'author', 'pages',
]

RATING_CHOICES = [
    (5, 'отлично'),
    (4, 'хорошо'),
    (3, 'удовлетворительно'),
    (2, 'неудовлетворительно'),
    (1, 'плохо'),
    (0, 'ужасно'),
]

ROLE_ADMIN = 'administrator'
ROLE_MODERATOR = 'moderator'
ROLE_USER = 'user'


def form_params():
    genre_ids = [int(x) for x in request.form.getlist('genre_ids') if x.isdigit()]
    params = {p: request.form.get(p, '').strip() for p in BOOK_PARAMS}
    params['genre_ids'] = genre_ids
    return params


def validate_book_params(params, require_cover=False):
    errors = []
    if not params['title']:
        errors.append('title')
    if not params['short_description']:
        errors.append('short_description')
    if not params['publisher']:
        errors.append('publisher')
    if not params['author']:
        errors.append('author')
    try:
        year = int(params['year'])
        if year < 0 or year > 9999:
            errors.append('year')
        params['year'] = year
    except (TypeError, ValueError):
        errors.append('year')
    try:
        pages = int(params['pages'])
        if pages <= 0:
            errors.append('pages')
        params['pages'] = pages
    except (TypeError, ValueError):
        errors.append('pages')
    if not params['genre_ids']:
        errors.append('genre_ids')
    if require_cover and not request.files.get('cover'):
        errors.append('cover')
    return errors


def review_context(book_id):
    book = book_repository.get_book_by_id(book_id)
    if book is None:
        abort(404)
    user_id = current_user.id if current_user.is_authenticated else None
    return {
        'book': book,
        'user_review': review_repository.get_user_review(book_id, user_id),
        'rating_choices': RATING_CHOICES,
        'description_html': render_markdown(book.short_description),
    }


@bp.route('/new')
@role_required(ROLE_ADMIN)
def new():
    return render_template(
        'books/new.html',
        book=book_repository.new_book(),
        genres=genre_repository.get_all_genres(),
        genre_ids=[],
        is_edit=False,
    )


@bp.route('/create', methods=['POST'])
@role_required(ROLE_ADMIN)
def create():
    params = form_params()
    errors = validate_book_params(params, require_cover=True)
    cover_file = request.files.get('cover')

    if errors or not cover_file or not cover_file.filename:
        flash(
            'При сохранении данных возникла ошибка. Проверьте корректность введённых данных.',
            'danger',
        )
        book = book_repository.new_book()
        for key in BOOK_PARAMS:
            setattr(book, key, params.get(key, ''))
        return render_template(
            'books/new.html',
            book=book,
            genres=genre_repository.get_all_genres(),
            genre_ids=params['genre_ids'],
            is_edit=False,
        )

    try:
        params['short_description'] = sanitize_markdown(params['short_description'])
        book = book_repository.create_book(**params, commit=False)
        cover_repository.add_cover(cover_file, book.id, commit=False)
        db.session.commit()
    except Exception:
        db.session.rollback()
        flash(
            'При сохранении данных возникла ошибка. Проверьте корректность введённых данных.',
            'danger',
        )
        book = book_repository.new_book()
        for key in BOOK_PARAMS:
            setattr(book, key, params.get(key, ''))
        return render_template(
            'books/new.html',
            book=book,
            genres=genre_repository.get_all_genres(),
            genre_ids=params['genre_ids'],
            is_edit=False,
        )

    return redirect(url_for('books.show', book_id=book.id))


@bp.route('/<int:book_id>')
def show(book_id):
    ctx = review_context(book_id)
    user_review = ctx['user_review']
    ctx['reviews'] = [
        review for review in ctx['book'].reviews
        if user_review is None or review.id != user_review.id
    ]
    ctx['can_review'] = (
        current_user.is_authenticated
        and current_user.has_role(ROLE_ADMIN, ROLE_MODERATOR, ROLE_USER)
        and ctx['user_review'] is None
    )
    ctx['can_add_to_collection'] = (
        current_user.is_authenticated
        and current_user.has_role(ROLE_USER)
    )
    if ctx['can_add_to_collection']:
        ctx['collections'] = collection_repository.get_user_collections(current_user.id)
    return render_template('books/show.html', **ctx)


@bp.route('/<int:book_id>/edit')
@role_required(ROLE_ADMIN, ROLE_MODERATOR)
def edit(book_id):
    book = book_repository.get_book_by_id(book_id)
    if book is None:
        abort(404)
    return render_template(
        'books/edit.html',
        book=book,
        genres=genre_repository.get_all_genres(),
        genre_ids=[g.id for g in book.genres],
        is_edit=True,
    )


@bp.route('/<int:book_id>/update', methods=['POST'])
@role_required(ROLE_ADMIN, ROLE_MODERATOR)
def update(book_id):
    book = book_repository.get_book_by_id(book_id)
    if book is None:
        abort(404)

    params = form_params()
    errors = validate_book_params(params)

    if errors:
        flash(
            'При сохранении данных возникла ошибка. Проверьте корректность введённых данных.',
            'danger',
        )
        for key in BOOK_PARAMS:
            setattr(book, key, params.get(key, ''))
        return render_template(
            'books/edit.html',
            book=book,
            genres=genre_repository.get_all_genres(),
            genre_ids=params['genre_ids'],
            is_edit=True,
        )

    try:
        params['short_description'] = sanitize_markdown(params['short_description'])
        book_repository.update_book(book, **params)
    except Exception:
        flash(
            'При сохранении данных возникла ошибка. Проверьте корректность введённых данных.',
            'danger',
        )
        for key in BOOK_PARAMS:
            setattr(book, key, params.get(key, ''))
        return render_template(
            'books/edit.html',
            book=book,
            genres=genre_repository.get_all_genres(),
            genre_ids=params['genre_ids'],
            is_edit=True,
        )

    return redirect(url_for('books.show', book_id=book.id))


@bp.route('/<int:book_id>/delete', methods=['POST'])
@role_required(ROLE_ADMIN)
def delete(book_id):
    book = book_repository.get_book_by_id(book_id)
    if book is None:
        abort(404)

    title = book.title
    try:
        book_repository.delete_book(book, cover_repository)
    except Exception:
        flash(
            'При сохранении данных возникла ошибка. Проверьте корректность введённых данных.',
            'danger',
        )
        return redirect(url_for('main.index'))

    flash(f'Книга «{title}» успешно удалена.', 'success')
    return redirect(url_for('main.index'))


@bp.route('/<int:book_id>/reviews/new')
@login_required
def new_review(book_id):
    ctx = review_context(book_id)
    if not current_user.has_role(ROLE_ADMIN, ROLE_MODERATOR, ROLE_USER):
        flash('У вас недостаточно прав для выполнения данного действия', 'danger')
        return redirect(url_for('main.index'))
    if ctx['user_review'] is not None:
        return redirect(url_for('books.show', book_id=book_id))
    return render_template('books/review_form.html', **ctx)


@bp.route('/<int:book_id>/reviews/create', methods=['POST'])
@login_required
def create_review(book_id):
    ctx = review_context(book_id)
    if not current_user.has_role(ROLE_ADMIN, ROLE_MODERATOR, ROLE_USER):
        flash('У вас недостаточно прав для выполнения данного действия', 'danger')
        return redirect(url_for('main.index'))
    if ctx['user_review'] is not None:
        return redirect(url_for('books.show', book_id=book_id))

    rating = request.form.get('rating')
    text = request.form.get('text', '').strip()
    valid_ratings = {str(value) for value, _ in RATING_CHOICES}

    if rating not in valid_ratings or not text:
        flash(
            'При сохранении данных возникла ошибка. Проверьте корректность введённых данных.',
            'danger',
        )
        return render_template('books/review_form.html', **ctx)

    try:
        review_repository.add_review(
            book_id=book_id,
            user_id=current_user.id,
            rating=int(rating),
            text=sanitize_markdown(text),
        )
    except Exception:
        flash(
            'При сохранении данных возникла ошибка. Проверьте корректность введённых данных.',
            'danger',
        )
        return render_template('books/review_form.html', **ctx)

    return redirect(url_for('books.show', book_id=book_id))
