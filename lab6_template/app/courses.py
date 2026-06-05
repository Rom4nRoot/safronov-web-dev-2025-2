from flask import Blueprint, render_template, request, flash, redirect, url_for, abort
from flask_login import login_required, current_user
from sqlalchemy.exc import IntegrityError

from app.models import db
from app.repositories import (
    CourseRepository,
    UserRepository,
    CategoryRepository,
    ImageRepository,
    ReviewRepository,
    SORT_OPTIONS,
    SORT_NEWEST,
)

user_repository = UserRepository(db)
course_repository = CourseRepository(db)
category_repository = CategoryRepository(db)
image_repository = ImageRepository(db)
review_repository = ReviewRepository(db)

bp = Blueprint('courses', __name__, url_prefix='/courses')

COURSE_PARAMS = [
    'author_id', 'name', 'category_id', 'short_desc', 'full_desc'
]

RATING_CHOICES = [
    (5, 'отлично'),
    (4, 'хорошо'),
    (3, 'удовлетворительно'),
    (2, 'неудовлетворительно'),
    (1, 'плохо'),
    (0, 'ужасно'),
]


def params():
    return {p: request.form.get(p) or None for p in COURSE_PARAMS}


def search_params():
    return {
        'name': request.args.get('name'),
        'category_ids': [x for x in request.args.getlist('category_ids') if x],
    }


def review_sort():
    sort = request.args.get('sort', SORT_NEWEST)
    if sort not in SORT_OPTIONS:
        sort = SORT_NEWEST
    return sort


def review_context(course_id):
    course = course_repository.get_course_by_id(course_id)
    if course is None:
        abort(404)
    user_id = current_user.id if current_user.is_authenticated else None
    return {
        'course': course,
        'user_review': review_repository.get_user_review(course_id, user_id),
        'rating_choices': RATING_CHOICES,
    }


@bp.route('/')
def index():
    pagination = course_repository.get_pagination_info(**search_params())
    courses = course_repository.get_all_courses(pagination=pagination)
    categories = category_repository.get_all_categories()
    return render_template('courses/index.html',
                           courses=courses,
                           categories=categories,
                           pagination=pagination,
                           search_params=search_params())


@bp.route('/new')
@login_required
def new():
    course = course_repository.new_course()
    categories = category_repository.get_all_categories()
    users = user_repository.get_all_users()
    return render_template('courses/new.html',
                           categories=categories,
                           users=users,
                           course=course)


@bp.route('/create', methods=['POST'])
@login_required
def create():
    f = request.files.get('background_img')
    img = None
    course = None

    try:
        if f and f.filename:
            img = image_repository.add_image(f)

        image_id = img.id if img else None
        course = course_repository.add_course(**params(), background_image_id=image_id)
    except IntegrityError as err:
        flash(f'Возникла ошибка при записи данных в БД. Проверьте корректность введённых данных. ({err})', 'danger')
        categories = category_repository.get_all_categories()
        users = user_repository.get_all_users()
        return render_template('courses/new.html',
                               categories=categories,
                               users=users,
                               course=course)

    flash(f'Курс {course.name} был успешно добавлен!', 'success')

    return redirect(url_for('courses.index'))


@bp.route('/<int:course_id>')
def show(course_id):
    ctx = review_context(course_id)
    ctx['reviews'] = review_repository.get_last_reviews(course_id)
    return render_template('courses/show.html', **ctx)


@bp.route('/<int:course_id>/reviews')
def reviews(course_id):
    ctx = review_context(course_id)
    sort = review_sort()
    pagination = review_repository.get_pagination_info(course_id, sort=sort)
    ctx.update({
        'reviews': review_repository.get_all_reviews(
            course_id, sort=sort, pagination=pagination,
        ),
        'pagination': pagination,
        'sort': sort,
        'sort_options': SORT_OPTIONS,
    })
    return render_template('courses/reviews.html', **ctx)


@bp.route('/<int:course_id>/reviews/create', methods=['POST'])
@login_required
def create_review(course_id):
    ctx = review_context(course_id)
    if ctx['user_review'] is not None:
        flash('Вы уже оставили отзыв на этот курс.', 'warning')
        return redirect(request.referrer or url_for('courses.show', course_id=course_id))

    rating = request.form.get('rating')
    text = request.form.get('text', '').strip()
    valid_ratings = {str(value) for value, _ in RATING_CHOICES}

    if rating not in valid_ratings or not text:
        flash('Заполните оценку и текст отзыва.', 'danger')
        next_url = request.form.get('next') or url_for('courses.show', course_id=course_id)
        return redirect(next_url)

    review_repository.add_review(
        course_id=course_id,
        user_id=current_user.id,
        rating=int(rating),
        text=text,
    )
    flash('Отзыв успешно добавлен.', 'success')
    next_url = request.form.get('next') or url_for('courses.show', course_id=course_id)
    return redirect(next_url)
