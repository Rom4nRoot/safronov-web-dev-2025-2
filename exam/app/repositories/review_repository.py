from app.models import Review


class ReviewRepository:
    def __init__(self, db):
        self.db = db

    def get_user_review(self, book_id, user_id):
        if user_id is None:
            return None
        return self.db.session.execute(
            self.db.select(Review).filter_by(book_id=book_id, user_id=user_id)
        ).scalar_one_or_none()

    def add_review(self, book_id, user_id, rating, text):
        review = Review(
            book_id=book_id,
            user_id=user_id,
            rating=rating,
            text=text,
        )
        try:
            self.db.session.add(review)
            self.db.session.commit()
        except Exception as e:
            self.db.session.rollback()
            raise e
        return review
