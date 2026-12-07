import hashlib
import hmac
import os
import re

import psycopg2
from argon2 import PasswordHasher
from argon2.exceptions import VerificationError
from flask import Flask, abort, redirect, render_template, request, session, url_for

app = Flask(__name__)
MODE = 'fixed'
app.secret_key = os.environ.get('APP_SESSION_SECRET', 'owasp-a04-' + MODE)
app.config['SESSION_COOKIE_NAME'] = 'a04_' + MODE + '_session'
app.config['SESSION_COOKIE_HTTPONLY'] = True
ph = PasswordHasher()
USERS = 'a04_' + MODE + '_users'
NOTES = 'a04_' + MODE + '_notes'
DEFAULT_ADMIN_USERNAME = 'admin'
DEFAULT_ADMIN_PASSWORD = 'admin'
DEFAULT_ADMIN_HASH = (
    hashlib.md5(DEFAULT_ADMIN_PASSWORD.encode()).hexdigest()
    if MODE == 'vuln' else ph.hash(DEFAULT_ADMIN_PASSWORD)
)


def db():
    conn = psycopg2.connect(
        host=os.getenv('DB_HOST', 'db'),
        dbname='postgres',
        user=os.getenv('DB_USER', 'BAC'),
        password=os.getenv('DB_PASSWORD', 'BAC'),
    )
    with conn.cursor() as cur:
        cur.execute(f"""CREATE TABLE IF NOT EXISTS {USERS} (
            id SERIAL PRIMARY KEY,
            username TEXT UNIQUE NOT NULL,
            password_hash TEXT NOT NULL
        )""")
        cur.execute(f"""CREATE TABLE IF NOT EXISTS {NOTES} (
            id SERIAL PRIMARY KEY,
            user_id INTEGER NOT NULL REFERENCES {USERS}(id) ON DELETE CASCADE,
            title VARCHAR(120) NOT NULL,
            content TEXT NOT NULL,
            created_at TIMESTAMPTZ NOT NULL DEFAULT NOW()
        )""")
        
        cur.execute(f'SELECT password_hash FROM {USERS} WHERE username=%s', (DEFAULT_ADMIN_USERNAME,))
        saved = cur.fetchone()
        if saved is None:
            cur.execute(
                f'INSERT INTO {USERS} (username, password_hash) VALUES (%s, %s) '
                'ON CONFLICT (username) DO NOTHING',
                (DEFAULT_ADMIN_USERNAME, DEFAULT_ADMIN_HASH)
            )
        else:
            if MODE == 'vuln':
                correct = hmac.compare_digest(saved[0], DEFAULT_ADMIN_HASH)
            else:
                try:
                    correct = ph.verify(saved[0], DEFAULT_ADMIN_PASSWORD)
                except (VerificationError, ValueError):
                    correct = False
            if not correct:
                cur.execute(
                    f'UPDATE {USERS} SET password_hash=%s WHERE username=%s',
                    (DEFAULT_ADMIN_HASH, DEFAULT_ADMIN_USERNAME)
                )
    conn.commit()
    return conn


def message_redirect(message, kind='msg'):
    return redirect(url_for('profile' if session.get('a04_uid') else 'login_page', **{kind: message}))


def current_user(conn):
    uid = session.get('a04_uid')
    if not isinstance(uid, int):
        return None
    with conn.cursor() as cur:
        cur.execute(f'SELECT id, username FROM {USERS} WHERE id=%s', (uid,))
        return cur.fetchone()


@app.get('/')
def index():
    if session.get('a04_uid'):
        return redirect(url_for('profile'))
    return render_template('index.html')


@app.get('/login')
def login_page():
    return render_template('login.html', error=request.args.get('error'), msg=request.args.get('msg'))


@app.get('/register')
def register_page():
    return render_template('register.html', error=request.args.get('error'))


@app.get('/profile')
def profile():
    conn = db()
    try:
        user = current_user(conn)
        if not user:
            return redirect(url_for('login_page'))
        with conn.cursor() as cur:
            cur.execute(f"SELECT id, title, content, created_at FROM {NOTES} WHERE user_id=%s ORDER BY id DESC", (user[0],))
            notes = cur.fetchall()
    finally:
        conn.close()
    return render_template('profile.html', username=user[1], notes=notes,
                           msg=request.args.get('msg'), error=request.args.get('error'))


@app.post('/register')
def register():
    username = (request.form.get('username') or '').strip()
    password = request.form.get('password') or ''
    if not re.fullmatch(r'[A-Za-z0-9_]{3,30}', username) or not (3 <= len(password) <= 100):
        return redirect(url_for('register_page', error='Логин: 3–30 символов, пароль: 3–100 символов'))
    digest = hashlib.md5(password.encode()).hexdigest() if MODE == 'vuln' else ph.hash(password)
    conn = db()
    try:
        with conn.cursor() as cur:
            cur.execute(f'INSERT INTO {USERS} (username, password_hash) VALUES (%s, %s) RETURNING id',
                        (username, digest))
            uid = cur.fetchone()[0]
        conn.commit()
    except psycopg2.errors.UniqueViolation:
        conn.rollback()
        return redirect(url_for('register_page', error='Этот логин уже занят'))
    finally:
        conn.close()
    session.clear()
    session['a04_uid'] = uid
    return redirect(url_for('profile'))


@app.post('/login')
def login():
    username = (request.form.get('username') or '').strip()
    password = request.form.get('password') or ''
    conn = db()
    try:
        with conn.cursor() as cur:
            cur.execute(f'SELECT id, password_hash FROM {USERS} WHERE username=%s', (username,))
            row = cur.fetchone()
    finally:
        conn.close()
    valid = False
    if row:
        if MODE == 'vuln':
            valid = hmac.compare_digest(hashlib.md5(password.encode()).hexdigest(), row[1])
        else:
            try:
                valid = ph.verify(row[1], password)
            except VerificationError:
                valid = False
    if not valid:
        return redirect(url_for('login_page', error='Неправильный логин или пароль'))
    session.clear()
    session['a04_uid'] = row[0]
    return redirect(url_for('profile'))


@app.post('/logout')
def logout():
    session.clear()
    return redirect(url_for('index'))


@app.post('/notes')
def add_note():
    title = (request.form.get('title') or '').strip()
    content = (request.form.get('content') or '').strip()
    if not title or not content or len(title) > 120 or len(content) > 10000:
        return message_redirect('Введите заголовок (до 120) и текст (до 10000 символов)', 'error')
    conn = db()
    try:
        user = current_user(conn)
        if not user:
            abort(401)
        with conn.cursor() as cur:
            cur.execute(f'INSERT INTO {NOTES} (user_id, title, content) VALUES (%s, %s, %s)',
                        (user[0], title, content))
        conn.commit()
    finally:
        conn.close()
    return redirect(url_for('profile', msg='Заметка сохранена'))


@app.post('/notes/<int:note_id>/delete')
def delete_note(note_id):
    conn = db()
    try:
        user = current_user(conn)
        if not user:
            abort(401)
        with conn.cursor() as cur:
            cur.execute(f'DELETE FROM {NOTES} WHERE id=%s AND user_id=%s', (note_id, user[0]))
        conn.commit()
    finally:
        conn.close()
    return redirect(url_for('profile', msg='Заметка удалена'))
