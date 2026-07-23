from flask import Flask, render_template, request, abort, redirect, session
import os
import shutil
from datetime import datetime

from werkzeug.security import generate_password_hash, check_password_hash

from settings import SECRET_KEY, UPLOADS_DIR
from db_scripts import *

app = Flask(__name__)
app.config["SECRET_KEY"] = SECRET_KEY

@app.before_request
def check_login():

    allowed = ["auth", "register", "static"]

    if request.endpoint in allowed:
        return

    if not session.get("user_id"):
        return redirect("/auth")

# ---------------- BACKUP ----------------
def backup_db():
    os.makedirs("backups", exist_ok=True)
    filename = f"backups/blog_{datetime.now().strftime('%Y%m%d_%H%M%S')}.db"
    shutil.copyfile("blog.db", filename)


@app.route("/backup-now")
def backup_now():

    if session.get("role") != "admin":
        abort(403)

    backup_db()
    return redirect("/index")


# ---------------- ROOT ----------------
@app.route("/")
def root():
    return redirect("/index")


# ---------------- AUTH ----------------
@app.route("/auth", methods=["GET", "POST"])
def auth():

    errors = []

    if session.get("user_id"):
        return redirect("/index")

    if request.method == "POST":

        login = request.form.get("login", "")
        password = request.form.get("password", "")

        open_db()
        user = get_user_by_login(login)
        close_db()

        if not user:
            errors.append("Невірний логін")
            return render_template("auth.html", errors=errors)

        if not check_password_hash(user["password"], password):
            errors.append("Невірний пароль")
            return render_template("auth.html", errors=errors)

        # ---------- SESSION ----------
        session["user_id"] = user["user_id"]
        session["login"] = user["login"]
        session["role"] = "admin" if user["login"] == "admin" else "user"
        session["is_admin"] = (session["role"] == "admin")

        return redirect("/index")

    return render_template("auth.html", errors=errors)


# ---------------- REGISTER ----------------
@app.route("/register", methods=["GET", "POST"])
def register():

    errors = []

    if request.method == "POST":

        name = request.form.get("name", "")
        login = request.form.get("login", "")
        password = request.form.get("password", "")

        if not name:
            errors.append("Введіть ім'я")

        if not login:
            errors.append("Введіть логін")

        if len(password) < 8:
            errors.append("Пароль мінімум 8 символів")

        open_db()

        if get_user_by_login(login):
            errors.append("Такий логін вже існує")

        if errors:
            close_db()
            return render_template("register.html", errors=errors)

        execute("""
            INSERT INTO users
            (name, image, login, password, description_short, description)
            VALUES (?,?,?,?,?,?)
        """, (
            name,
            "avatar.jpg",
            login,
            generate_password_hash(password),
            "",
            ""
        ))

        close_db()

        return redirect("/auth")

    return render_template("register.html", errors=errors)


# ---------------- LOGOUT ----------------
@app.route("/out")
def logout():
    session.clear()
    return redirect("/auth")


# ---------------- USER EDIT ----------------
@app.route("/user/edit", methods=["GET", "POST"])
def user_edit():

    if session.get("role") != "admin":
        abort(403)

    errors = []

    open_db()
    user = get_user()
    close_db()

    if request.method == "POST":

        name = request.form["name"]
        login = request.form["login"]
        description_short = request.form["description_short"]
        description = request.form["description"]
        password = request.form["password"]
        password2 = request.form["password2"]

        image_file = request.files["image"]
        image = user["image"]

        if not name:
            errors.append("Ім'я не може бути порожнім")

        if not login:
            errors.append("Логін не може бути порожнім")

        if password:
            if len(password) < 8:
                errors.append("Пароль мінімум 8 символів")
            if password != password2:
                errors.append("Паролі не співпадають")

        if image_file and image_file.filename:
            os.makedirs(UPLOADS_DIR, exist_ok=True)
            image = image_file.filename
            image_file.save(os.path.join(UPLOADS_DIR, image))

        if not errors:

            if password:
                password_hash = generate_password_hash(password)
            else:
                password_hash = user["password"]

            open_db()
            update_user(
                user["user_id"],
                name,
                login,
                password_hash,
                image,
                description_short,
                description
            )
            close_db()

            return redirect("/about")

    return render_template("user_edit.html", user=user, errors=errors)


# ---------------- INDEX ----------------
@app.route("/index")
def index():

    open_db()

    categories = get_all_categories()

    posts = []
    current_category = None

    if categories:

        category_id = request.args.get("category")

        if category_id:
            category_id = int(category_id)
        else:
            category_id = categories[0]["category_id"]

        current_category = get_category(category_id)
        posts = get_posts(category_id)

    close_db()

    return render_template(
        "index.html",
        categories=categories,
        current_category=current_category,
        posts=posts
    )

# ---------------- ABOUT ----------------
@app.route("/about")
def about():

    if not session.get("user_id"):
        return redirect("/auth")

    open_db()
    user = get_user()
    close_db()

    return render_template(
        "about.html",
        user=user,
        is_admin=session.get("is_admin")
    )


# ---------------- CATEGORY ----------------
@app.route("/category/add", methods=["GET", "POST"])
def category_add():

    if session.get("role") != "admin":
        abort(403)

    if request.method == "POST":

        name = request.form["name"]

        if name:
            open_db()
            add_category(name)
            close_db()

            return redirect("/index")

    return render_template("category_add.html")


# ---------------- POST ADD ----------------
@app.route("/post/add/<int:category_id>", methods=["GET", "POST"])
def post_add(category_id):

    if session.get("role") != "admin":
        abort(403)

    open_db()
    category = get_category(category_id)
    close_db()

    if not category:
        abort(404)

    errors = []

    if request.method == "POST":

        title = request.form["title"]
        text = request.form["text"]

        if not title:
            errors.append("Введіть заголовок")

        if not text:
            errors.append("Введіть текст")

        filename = None
        image = request.files["image"]

        if image and image.filename:

            os.makedirs(UPLOADS_DIR, exist_ok=True)
            filename = image.filename
            image.save(os.path.join(UPLOADS_DIR, filename))

        if not errors:

            open_db()
            add_post(category_id, title, text, filename)
            close_db()

            return redirect(f"/index?category={category_id}")

    return render_template("post_add.html", category=category, errors=errors)

@app.route("/post/edit/<int:post_id>", methods=["GET", "POST"])
def post_edit(post_id):

    if session.get("role") != "admin":
        abort(403)

    open_db()

    post = execute(
        "SELECT * FROM posts WHERE post_id=?",
        (post_id,)
    ).fetchone()

    if not post:
        close_db()
        abort(404)

    errors = []

    if request.method == "POST":

        title = request.form.get("title", "")
        text = request.form.get("text", "")

        if not title:
            errors.append("Введіть заголовок")

        if not text:
            errors.append("Введіть текст")

        image_name = post["image"]

        image = request.files.get("image")

        if image and image.filename:
            os.makedirs(UPLOADS_DIR, exist_ok=True)
            image_name = image.filename
            image.save(os.path.join(UPLOADS_DIR, image_name))

        if not errors:

            execute("""
            UPDATE posts
            SET title=?,
                text=?,
                image=?
            WHERE post_id=?
            """,
            (
                title,
                text,
                image_name,
                post_id
            ))

            close_db()

            return redirect(f"/index?category={post['category_id']}")

    close_db()

    return render_template(
        "post_edit.html",
        post=post,
        errors=errors
    )
# ---------------- DELETE POST ----------------
@app.route("/post/delete/<int:post_id>")
def delete_post_route(post_id):

    if session.get("role") != "admin":
        abort(403)

    open_db()

    post = execute(
        "SELECT * FROM posts WHERE post_id=?",
        (post_id,)
    ).fetchone()

    if not post:
        close_db()
        abort(404)

    category_id = post["category_id"]

    delete_post(post_id)

    close_db()

    return redirect(f"/index?category={category_id}")


# ---------------- CATEGORY DELETE ----------------
@app.route("/category/delete/<int:category_id>")
def category_delete(category_id):

    if session.get("role") != "admin":
        abort(403)

    open_db()
    delete_category(category_id)
    close_db()

    return redirect("/index")


# ---------------- VIEW POST ----------------
@app.route("/post/view/<int:post_id>")
def post_view(post_id):

    if not session.get("user_id"):
        return redirect("/auth")

    open_db()

    post = execute(
        "SELECT * FROM posts WHERE post_id=?",
        (post_id,)
    ).fetchone()

    if not post:
        close_db()
        abort(404)

    category = get_category(post["category_id"])

    close_db()

    return render_template("post_view.html", post=post, category=category)


# ---------------- CONTEXT ----------------
@app.context_processor
def inject_session():
    return dict(session=session)


# ---------------- INIT ----------------
if __name__ == "__main__":

    open_db()
    create_tables()

    if not get_user_by_login("admin"):
        add_default_user()

    close_db()

    app.run(debug=True)