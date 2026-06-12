from app.models import Genre


class GenreRepository:
    def __init__(self, db):
        self.db = db

    def get_all_genres(self):
        return self.db.session.execute(
            self.db.select(Genre).order_by(Genre.name)
        ).scalars().all()

    def get_by_ids(self, genre_ids):
        if not genre_ids:
            return []
        return self.db.session.execute(
            self.db.select(Genre).filter(Genre.id.in_(genre_ids))
        ).scalars().all()
