from app.models import User


class UserRepository:
    def __init__(self, db):
        self.db = db

    def get_user_by_id(self, user_id):
        return self.db.session.get(User, int(user_id))

    def get_user_by_login(self, login):
        return self.db.session.execute(
            self.db.select(User).filter_by(login=login)
        ).scalar_one_or_none()
