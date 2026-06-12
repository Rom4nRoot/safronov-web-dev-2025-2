SET NAMES utf8mb4;
SET FOREIGN_KEY_CHECKS = 0;

DROP TABLE IF EXISTS `books`;

CREATE TABLE books (
	id INTEGER NOT NULL AUTO_INCREMENT, 
	title VARCHAR(255) NOT NULL, 
	short_description TEXT NOT NULL, 
	year INTEGER NOT NULL, 
	publisher VARCHAR(255) NOT NULL, 
	author VARCHAR(255) NOT NULL, 
	pages INTEGER NOT NULL, 
	CONSTRAINT pk_books PRIMARY KEY (id)
)

;

DROP TABLE IF EXISTS `genres`;

CREATE TABLE genres (
	id INTEGER NOT NULL AUTO_INCREMENT, 
	name VARCHAR(100) NOT NULL, 
	CONSTRAINT pk_genres PRIMARY KEY (id), 
	CONSTRAINT uq_genres_name UNIQUE (name)
)

;

DROP TABLE IF EXISTS `roles`;

CREATE TABLE roles (
	id INTEGER NOT NULL AUTO_INCREMENT, 
	name VARCHAR(100) NOT NULL, 
	description TEXT NOT NULL, 
	CONSTRAINT pk_roles PRIMARY KEY (id)
)

;

DROP TABLE IF EXISTS `book_genres`;

CREATE TABLE book_genres (
	book_id INTEGER NOT NULL, 
	genre_id INTEGER NOT NULL, 
	CONSTRAINT pk_book_genres PRIMARY KEY (book_id, genre_id), 
	CONSTRAINT fk_book_genres_book_id_books FOREIGN KEY(book_id) REFERENCES books (id) ON DELETE CASCADE, 
	CONSTRAINT fk_book_genres_genre_id_genres FOREIGN KEY(genre_id) REFERENCES genres (id) ON DELETE CASCADE
)

;

DROP TABLE IF EXISTS `covers`;

CREATE TABLE covers (
	id INTEGER NOT NULL AUTO_INCREMENT, 
	filename VARCHAR(255) NOT NULL, 
	mime_type VARCHAR(100) NOT NULL, 
	md5_hash VARCHAR(32) NOT NULL, 
	book_id INTEGER NOT NULL, 
	CONSTRAINT pk_covers PRIMARY KEY (id), 
	CONSTRAINT uq_covers_book_id UNIQUE (book_id), 
	CONSTRAINT fk_covers_book_id_books FOREIGN KEY(book_id) REFERENCES books (id) ON DELETE CASCADE
)

;

DROP TABLE IF EXISTS `users`;

CREATE TABLE users (
	id INTEGER NOT NULL AUTO_INCREMENT, 
	login VARCHAR(100) NOT NULL, 
	password_hash VARCHAR(200) NOT NULL, 
	last_name VARCHAR(100) NOT NULL, 
	first_name VARCHAR(100) NOT NULL, 
	middle_name VARCHAR(100), 
	role_id INTEGER NOT NULL, 
	CONSTRAINT pk_users PRIMARY KEY (id), 
	CONSTRAINT uq_users_login UNIQUE (login), 
	CONSTRAINT fk_users_role_id_roles FOREIGN KEY(role_id) REFERENCES roles (id)
)

;

DROP TABLE IF EXISTS `collections`;

CREATE TABLE collections (
	id INTEGER NOT NULL AUTO_INCREMENT, 
	name VARCHAR(255) NOT NULL, 
	user_id INTEGER NOT NULL, 
	CONSTRAINT pk_collections PRIMARY KEY (id), 
	CONSTRAINT fk_collections_user_id_users FOREIGN KEY(user_id) REFERENCES users (id) ON DELETE CASCADE
)

;

DROP TABLE IF EXISTS `reviews`;

CREATE TABLE reviews (
	id INTEGER NOT NULL AUTO_INCREMENT, 
	book_id INTEGER NOT NULL, 
	user_id INTEGER NOT NULL, 
	rating INTEGER NOT NULL, 
	text TEXT NOT NULL, 
	created_at DATETIME NOT NULL DEFAULT now(), 
	CONSTRAINT pk_reviews PRIMARY KEY (id), 
	CONSTRAINT uq_reviews_book_user UNIQUE (book_id, user_id), 
	CONSTRAINT fk_reviews_book_id_books FOREIGN KEY(book_id) REFERENCES books (id) ON DELETE CASCADE, 
	CONSTRAINT fk_reviews_user_id_users FOREIGN KEY(user_id) REFERENCES users (id) ON DELETE CASCADE
)

;

DROP TABLE IF EXISTS `collection_books`;

CREATE TABLE collection_books (
	collection_id INTEGER NOT NULL, 
	book_id INTEGER NOT NULL, 
	CONSTRAINT pk_collection_books PRIMARY KEY (collection_id, book_id), 
	CONSTRAINT fk_collection_books_collection_id_collections FOREIGN KEY(collection_id) REFERENCES collections (id) ON DELETE CASCADE, 
	CONSTRAINT fk_collection_books_book_id_books FOREIGN KEY(book_id) REFERENCES books (id) ON DELETE CASCADE
)

;

SET FOREIGN_KEY_CHECKS = 1;
