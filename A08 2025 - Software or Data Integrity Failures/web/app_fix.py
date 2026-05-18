from flask import Flask, render_template, request, redirect, make_response, url_for, jsonify
from flask_cors import CORS
import jwt
import psycopg2
import bcrypt
from functools import wraps
import json
import hmac
import hashlib
import base64
from datetime import datetime

def get_db():
    conn = psycopg2.connect(host='localhost', port='5432', database='BAC', user='BAC', password='BAC')
    return conn

app = Flask(__name__)
CORS(app)

SECRET_KEY = b'super-secret-key-change-in-production-2025'

def sign_theme_data(theme_data: dict) -> tuple:
    json_str = json.dumps(theme_data, sort_keys=True)
    signature = hmac.new(SECRET_KEY, json_str.encode(), hashlib.sha256).hexdigest()
    return json_str, signature

def verify_theme_data(json_str: str, signature: str) -> dict | None:
    expected = hmac.new(SECRET_KEY, json_str.encode(), hashlib.sha256).hexdigest()
    if hmac.compare_digest(expected, signature):
        return json.loads(json_str)
    return None

@app.route("/")
def home():
    return render_template("index.html")

@app.route("/register", methods=['GET', 'POST'])
def register_page():
    if request.method == 'GET':
        return render_template("register.html")
    
    if request.method == 'POST':
        username = request.form.get('username')
        password = request.form.get('password')
        confirm_password = request.form.get('confirm_password')
        
        if confirm_password != password:
            return "Пароли не одинаковые"
        hash_password = bcrypt.hashpw(password.encode('utf-8'), bcrypt.gensalt(rounds=10, prefix=b'2a'))
        
        conn = get_db()
        cur = conn.cursor()
       
        cur.execute("""
                    INSERT INTO users (login, password_hash, role) VALUES (%s, %s, 'user')
                    """, (username, hash_password.decode('utf-8')))
        conn.commit()
        
        cur.close()
        conn.close() 
        
        return redirect('/login')

@app.route("/login", methods=['GET', 'POST'])
def login_page():
    if request.method == "GET":
        return render_template("login.html")
    
    if request.method == "POST":
        username = request.form.get('login')
        password = request.form.get('password')

        conn = get_db()
        cur = conn.cursor()  

        cur.execute("""select id, login, password_hash, role FROM users WHERE login = %s""", (username,))
        user = cur.fetchone()
        if not user:
            return "Неверный логин или пароль"
        
        user_id, user, password_hash, role = user

        if bcrypt.checkpw(password.encode('UTF-8'), password_hash.encode('UTF-8')):
            token = jwt.encode({'id': user_id, 'user': user, "exp": 1874352111}, 'secret', 'HS256')
            response = make_response(redirect(url_for('profile_page')))
            response.set_cookie('token', token, httponly=False)
            return response
        else:
            return redirect("/login")

def get_user():
    token = request.cookies.get('token')
    if not token:
        return None
    try:
        data = jwt.decode(token, 'secret', 'HS256')
        return data
    except:
        return None

# ========== НОВЫЙ ФУНКЦИОНАЛ: СМЕНА ТЕМЫ ЧЕРЕЗ PICKLE (УЯЗВИМОСТЬ) ==========

@app.route("/set-theme", methods=['POST'])
def set_theme():
    theme = request.form.get('theme', 'light')
    theme_data = {
        'theme': theme,
        'timestamp': str(datetime.now())
    }
    json_str, signature = sign_theme_data(theme_data)
    combined = f"{json_str}|{signature}"
    encoded = base64.b64encode(combined.encode()).decode()
    
    response = make_response(redirect(url_for('profile_page')))
    response.set_cookie('theme_settings', encoded, httponly=True, max_age=31536000)
    return response

@app.route("/get-theme")
def get_theme():
    encoded = request.cookies.get('theme_settings')
    if encoded:
        try:
            decoded = base64.b64decode(encoded).decode()
            json_str, signature = decoded.rsplit('|', 1)
            theme_data = verify_theme_data(json_str, signature)
            if theme_data:
                return jsonify({'theme': theme_data['theme']})
        except Exception as e:
            print(f"[ERROR] {e}")
    return jsonify({'theme': 'light'})

# ========== ОСТАЛЬНЫЕ МАРШРУТЫ ==========

@app.route("/profile")
def profile_page():
    user = get_user()
    if not user:
        return redirect(url_for('login_page'))
    return render_template("profile.html", user=user.get('user'), user_id=user.get('id'))

@app.route('/create-note', methods=['POST'])
def create_note():
    user = get_user()
    if not user:
        return redirect(url_for('login_page'))
    user_id = user.get('id')

    header_note = request.form.get('noteTitle')
    text_note = request.form.get('noteContent')
    
    conn = get_db()
    cur = conn.cursor()
    cur.execute("INSERT INTO notes (note_header, text_of_note, owner_note) VALUES (%s,%s,%s)", (header_note, text_note, user_id))
    conn.commit()
    cur.close()
    conn.close() 
    return redirect(url_for('profile_page'))

@app.route('/get-notes')
def get_note():
    user_id = request.args.get('user_id')
    user_cookie_id = get_user()
    
    if int(user_id) != user_cookie_id.get('id'):
        return '403'
    
    conn = get_db()
    cur = conn.cursor()
    cur.execute("SELECT * FROM notes WHERE owner_note = %s", (user_id,))
    rows = cur.fetchall()
    cur.close()
    conn.close()
    
    notes = []
    for row in rows:
        notes.append({
            'id': row[0],
            'note_header': row[1],
            'text_of_note': row[2],
            'owner_note': row[3]
        })
    return notes

if __name__ == '__main__':
    app.run(debug=True)