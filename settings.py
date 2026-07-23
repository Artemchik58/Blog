import os

BASE_DIR = os.path.dirname(os.path.abspath(__file__))

STATIC_DIR = os.path.join(BASE_DIR, "static")
UPLOADS_DIR = os.path.join(STATIC_DIR, "uploads")

DB_NAME = "blog.db"
DB_PATH = os.path.join(BASE_DIR, DB_NAME)

SECRET_KEY = "super_secret_key"