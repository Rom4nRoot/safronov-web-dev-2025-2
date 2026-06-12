from flask import Blueprint, render_template, send_from_directory, current_app, abort

from app.books import ROLE_ADMIN, ROLE_MODERATOR
from app.models import db
from app.repositories import BookRepository, CoverRepository

book_repository = BookRepository(db)
cover_repository = CoverRepository(db)

bp = Blueprint('main', __name__)


@bp.route('/')
def index():
    pagination = book_repository.get_pagination_info(
        per_page=current_app.config.get('BOOKS_PER_PAGE', 10),
    )
    books = book_repository.get_books(pagination=pagination)
    return render_template(
        'index.html',
        books=books,
        pagination=pagination,
        ROLE_ADMIN=ROLE_ADMIN,
        ROLE_MODERATOR=ROLE_MODERATOR,
    )


@bp.route('/covers/<int:cover_id>')
def cover(cover_id):
    cover_obj = cover_repository.get_by_id(cover_id)
    if cover_obj is None:
        abort(404)
    return send_from_directory(
        current_app.config['UPLOAD_FOLDER'],
        cover_obj.storage_filename,
    )
