import hashlib
import os

from flask import current_app
from werkzeug.utils import secure_filename

from app.models import Cover


class CoverRepository:
    def __init__(self, db):
        self.db = db

    def get_by_id(self, cover_id):
        return self.db.session.get(Cover, cover_id)

    def get_by_md5(self, md5_hash):
        return self.db.session.execute(
            self.db.select(Cover).filter_by(md5_hash=md5_hash)
        ).scalar_one_or_none()

    def add_cover(self, file, book_id, commit=True):
        md5_hash = self._compute_md5(file)
        existing = self.get_by_md5(md5_hash)
        saved_path = None

        cover = Cover(
            filename=secure_filename(file.filename),
            mime_type=file.mimetype or 'application/octet-stream',
            md5_hash=md5_hash,
            book_id=book_id,
        )

        try:
            self.db.session.add(cover)
            self.db.session.flush()

            if existing is not None:
                cover.filename = existing.filename
            else:
                saved_path = os.path.join(
                    current_app.config['UPLOAD_FOLDER'],
                    cover.storage_filename,
                )
                file.save(saved_path)

            if commit:
                self.db.session.commit()
        except Exception as e:
            self.db.session.rollback()
            if saved_path and os.path.exists(saved_path):
                os.remove(saved_path)
            raise e

        return cover

    def delete_cover_file(self, cover):
        if cover is None:
            return
        path = os.path.join(
            current_app.config['UPLOAD_FOLDER'],
            cover.storage_filename,
        )
        if os.path.exists(path):
            other = self.db.session.execute(
                self.db.select(Cover).filter(
                    Cover.md5_hash == cover.md5_hash,
                    Cover.id != cover.id,
                )
            ).scalars().first()
            if other is None:
                os.remove(path)

    @staticmethod
    def _compute_md5(file):
        md5_hash = hashlib.md5(file.read()).hexdigest()
        file.seek(0)
        return md5_hash
