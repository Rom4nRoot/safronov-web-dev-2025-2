#!/bin/bash

DB_USER="${DB_USER:-std_NNNN_exam}"
DB_HOST="${DB_HOST:-std-mysql}"
DB_NAME="${DB_NAME:-std_NNNN_exam}"

cd "$(dirname "$0")"

echo "Выгрузка схемы в database-schema.sql ..."
mysqldump --no-data --column-statistics=0 -u "$DB_USER" -h "$DB_HOST" -p "$DB_NAME" > database-schema.sql

echo "Выгрузка данных в database.sql ..."
mysqldump --column-statistics=0 -u "$DB_USER" -h "$DB_HOST" -p "$DB_NAME" > database.sql

echo "Готово."
