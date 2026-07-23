import sqlite3
from settings import DB_PATH
from werkzeug.security import generate_password_hash

conn = None
cursor = None


# ---------- DB ----------
def open_db():
    global conn, cursor
    conn = sqlite3.connect(DB_PATH)
    conn.row_factory = sqlite3.Row
    cursor = conn.cursor()
    cursor.execute("PRAGMA foreign_keys = ON")


def close_db():
    global conn, cursor
    if cursor:
        cursor.close()
    if conn:
        conn.close()


def execute(query, params=None):
    if params:
        cursor.execute(query, params)
    else:
        cursor.execute(query)
    conn.commit()
    return cursor


# ---------- TABLES ----------
def create_tables():

    execute("""
    CREATE TABLE IF NOT EXISTS categories(
        category_id INTEGER PRIMARY KEY AUTOINCREMENT,
        category_name TEXT NOT NULL
    )
    """)

    execute("""
    CREATE TABLE IF NOT EXISTS users(
        user_id INTEGER PRIMARY KEY AUTOINCREMENT,
        name TEXT,
        image TEXT,
        login TEXT UNIQUE,
        password TEXT,
        description_short TEXT,
        description TEXT
    )
    """)

    execute("""
    CREATE TABLE IF NOT EXISTS posts(
        post_id INTEGER PRIMARY KEY AUTOINCREMENT,
        category_id INTEGER,
        title TEXT,
        text TEXT,
        image TEXT,
        datetime TEXT DEFAULT CURRENT_TIMESTAMP,
        FOREIGN KEY(category_id) REFERENCES categories(category_id)
    )
    """)


# ---------- USERS ----------
def get_user():
    return execute("SELECT * FROM users LIMIT 1").fetchone()


def get_user_by_login(login):
    return execute(
        "SELECT * FROM users WHERE login = ?",
        (login,)
    ).fetchone()


def add_default_user():
    execute("""
    INSERT INTO users(name, image, login, password, description_short, description)
    VALUES(?,?,?,?,?,?)
    """, (
        "Admin",
        "avatar.jpg",
        "admin",
        generate_password_hash("1234"),
        "Адміністратор",
        "Головний користувач"
    ))


def add_user(login, password):
    execute("""
    INSERT INTO users(name, image, login, password, description_short, description)
    VALUES(?,?,?,?,?,?)
    """, (
        login,
        "avatar.jpg",
        login,
        generate_password_hash(password),
        "Новий користувач",
        "Без опису"
    ))


def update_user(user_id, name, login, password, image, description_short, description):
    execute("""
        UPDATE users
        SET name = ?,
            login = ?,
            password = ?,
            image = ?,
            description_short = ?,
            description = ?
        WHERE user_id = ?
    """, (name, login, password, image, description_short, description, user_id))


# ---------- CATEGORIES ----------
def get_categories():
    return execute("SELECT * FROM categories").fetchall()


def get_category(category_id):
    return execute(
        "SELECT * FROM categories WHERE category_id = ?",
        (category_id,)
    ).fetchone()


# ---------- CATEGORY CRUD ----------

def add_category(name):
    execute(
        "INSERT INTO categories(category_name) VALUES(?)",
        (name,)
    )


def delete_category(category_id):
    execute(
        "DELETE FROM categories WHERE category_id = ?",
        (category_id,)
    )


def update_category(category_id, name):
    execute(
        """
        UPDATE categories
        SET category_name = ?
        WHERE category_id = ?
        """,
        (name, category_id)
    )


def get_all_categories():
    return execute(
        """
        SELECT *
        FROM categories
        ORDER BY category_name
        """
    ).fetchall()


# ---------- POSTS ----------
def get_posts(category_id):
    return execute("""
        SELECT posts.*, categories.category_name
        FROM posts
        JOIN categories ON posts.category_id = categories.category_id
        WHERE posts.category_id = ?
        ORDER BY datetime DESC
    """, (category_id,)).fetchall()


def add_post(category_id, title, text, image=None):
    execute("""
        INSERT INTO posts(category_id, title, text, image)
        VALUES(?,?,?,?)
    """, (category_id, title, text, image))


def delete_post(post_id):
    execute("DELETE FROM posts WHERE post_id = ?", (post_id,))