from app.models import Review, Course

SORT_NEWEST = 'newest'
SORT_POSITIVE = 'positive'
SORT_NEGATIVE = 'negative'

SORT_OPTIONS = {
    SORT_NEWEST: 'По новизне',
    SORT_POSITIVE: 'Сначала положительные',
    SORT_NEGATIVE: 'Сначала отрицательные',
}


class ReviewRepository:
    def __init__(self, db):
        self.db = db

    def _course_reviews_query(self, course_id, sort=SORT_NEWEST):
        query = self.db.select(Review).filter_by(course_id=course_id)

        if sort == SORT_POSITIVE:
            query = query.order_by(Review.rating.desc(), Review.created_at.desc())
        elif sort == SORT_NEGATIVE:
            query = query.order_by(Review.rating.asc(), Review.created_at.desc())
        else:
            query = query.order_by(Review.created_at.desc())

        return query

    def get_last_reviews(self, course_id, limit=5):
        query = self._course_reviews_query(course_id).limit(limit)
        return self.db.session.execute(query).scalars().all()

    def get_pagination_info(self, course_id, sort=SORT_NEWEST):
        query = self._course_reviews_query(course_id, sort)
        return self.db.paginate(query)

    def get_all_reviews(self, course_id, sort=SORT_NEWEST, pagination=None):
        if pagination is not None:
            return pagination.items
        return self.db.session.execute(
            self._course_reviews_query(course_id, sort)
        ).scalars().all()

    def get_user_review(self, course_id, user_id):
        if user_id is None:
            return None
        query = self.db.select(Review).filter_by(
            course_id=course_id,
            user_id=user_id,
        )
        return self.db.session.execute(query).scalar()

    def add_review(self, course_id, user_id, rating, text):
        course = self.db.session.get(Course, course_id)
        review = Review(
            course_id=course_id,
            user_id=user_id,
            rating=rating,
            text=text,
        )
        try:
            self.db.session.add(review)
            course.rating_sum += rating
            course.rating_num += 1
            self.db.session.commit()
        except Exception as e:
            self.db.session.rollback()
            raise e
        return review
