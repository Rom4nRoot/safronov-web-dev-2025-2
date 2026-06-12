import os

SECRET_KEY = 'exam-secret-key'

SQLALCHEMY_DATABASE_URI = 'sqlite:///library.db'
SQLALCHEMY_TRACK_MODIFICATIONS = False
SQLALCHEMY_ECHO = True

UPLOAD_FOLDER = os.path.join(
    os.path.dirname(os.path.abspath(__file__)),
    '..',
    'media',
    'covers',
)

BOOKS_PER_PAGE = 10
