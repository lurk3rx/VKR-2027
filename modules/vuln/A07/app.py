import os
from flask import Flask, render_template, request, redirect, make_response, url_for, jsonify, session
from flask_cors import CORS
import jwt
import psycopg2
import bcrypt
import random
import time
from functools import wraps
from datetime import datetime, timedelta
from collections import defaultdict

def get_db():
    conn = psycopg2.connect(host=os.environ.get('DB_HOST', 'db'), port=5432, database=os.environ['DB_NAME'], user=os.environ.get('DB_USER', 'BAC'), password=os.environ.get('DB_PASSWORD', 'BAC'))
    return conn

app = Flask(__name__)
app.secret_key = 'secret'
CORS(app)

twofa_attempts = defaultdict(list)

MAX_2FA_ATTEMPTS = 5
BLOCK_DURATION_MINUTES = 15
TWOFA_CODE_LIFETIME = 300

def check_bruteforce_protection(login):
    current_time = datetime.now()
    
    if login in twofa_attempts:
        twofa_attempts[login] = [
            attempt_time for attempt_time in twofa_attempts[login]
            if current_time - attempt_time < timedelta(minutes=BLOCK_DURATION_MINUTES)
        ]

    if len(twofa_attempts[login]) >= MAX_2FA_ATTEMPTS:
        oldest_attempt = min(twofa_attempts[login])
        time_passed = (current_time - oldest_attempt).seconds // 60
        remaining_minutes = BLOCK_DURATION_MINUTES - time_passed
        
        return False, remaining_minutes
    
    return True, 0

def record_failed_attempt(login):
    twofa_attempts[login].append(datetime.now())
    
    if len(twofa_attempts[login]) > MAX_2FA_ATTEMPTS * 2:
        twofa_attempts[login] = twofa_attempts[login][-MAX_2FA_ATTEMPTS:]

def clear_attempts(login):
    if login in twofa_attempts:
        del twofa_attempts[login]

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
       
        try:
            cur.execute("""
                        INSERT INTO users (login, password_hash, role) VALUES (%s, %s, 'user')
                        """, (username, hash_password.decode('utf-8')))
            conn.commit()
        except psycopg2.IntegrityError:
            conn.rollback()
            return "Пользователь с таким логином уже существует"
        finally:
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

        cur.execute("""SELECT id, login, password_hash, role FROM users WHERE login = %s""", (username,))
        user = cur.fetchone()
        cur.close()
        conn.close()
        
        if not user:
            return "Неверный логин или пароль"
        
        user_id, user_login, password_hash, role = user

        if bcrypt.checkpw(password.encode('UTF-8'), password_hash.encode('UTF-8')):
            session['pending_user_id'] = user_id
            session['pending_user_login'] = user_login
            session['pending_user_role'] = role
            session['twofa_code_generated_at'] = time.time()
            
            two_fa_code = random.randint(1000, 9999)
            
            conn = get_db()
            cur = conn.cursor()
            
            cur.execute("DELETE FROM otp_codes WHERE code_owner = %s", (user_login,))
            
            cur.execute("""
                        INSERT INTO otp_codes (code, code_owner) VALUES (%s, %s)
                        """, (two_fa_code, user_login))
            conn.commit()
            cur.close()
            conn.close()
            
            print(f"[2FA] Код для {user_login}: {two_fa_code}")
            
            return render_template("2fa.html", message=f"Код отправлен (код: {two_fa_code})")
        else:
            return "Неверный логин или пароль"

@app.route("/verify-2fa", methods=['POST'])
def verify_2fa():
    if request.method == "POST":
        otp_code = request.form.get('otp_code')
        
        if 'pending_user_id' not in session:
            return redirect("/login")
        
        user_id = session['pending_user_id']
        user_login = session['pending_user_login']
        user_role = session['pending_user_role']
        
        is_allowed, remaining_minutes = check_bruteforce_protection(user_login)
        
        if not is_allowed:
            return render_template("2fa.html", 
                                 error=f"Слишком много неудачных попыток. Подождите {remaining_minutes} минут перед следующей попыткой.")
        
        code_generated_at = session.get('twofa_code_generated_at', 0)
        current_time = time.time()
        
        if current_time - code_generated_at > TWOFA_CODE_LIFETIME:
            record_failed_attempt(user_login)
            session.pop('pending_user_id', None)
            session.pop('pending_user_login', None)
            session.pop('pending_user_role', None)
            session.pop('twofa_code_generated_at', None)
            return render_template("2fa.html", 
                                 error="Код подтверждения истек. Пожалуйста, войдите заново.",
                                 expired=True)
        
        conn = get_db()
        cur = conn.cursor()
        
        
        cur.execute("""
                    SELECT code 
                    FROM otp_codes 
                    WHERE code_owner = %s 
                    ORDER BY id_code DESC 
                    LIMIT 1
                    """, (user_login,))
        result = cur.fetchone()
        
        cur.close()
        conn.close()
        
        if result is None:
            record_failed_attempt(user_login)
            return render_template("2fa.html", 
                                 error="Код не найден. Пожалуйста, войдите заново.")
        
        stored_code = result[0]
        
        if int(otp_code) == stored_code:
            clear_attempts(user_login)
            
            token = jwt.encode({
                'id': user_id, 
                'user': user_login,
                'role': user_role,
                'exp': datetime.utcnow() + timedelta(hours=24)
            }, 'secret', algorithm='HS256')
            
            conn = get_db()
            cur = conn.cursor()
            cur.execute("DELETE FROM otp_codes WHERE code_owner = %s", (user_login,))
            conn.commit()
            cur.close()
            conn.close()
            
            session.clear()
            
            response = make_response(redirect(url_for('profile_page')))
            response.set_cookie('token', token, httponly=False, max_age=86400)
            
            return response
        else:
            record_failed_attempt(user_login)
            
            current_attempts = len(twofa_attempts[user_login])
            remaining_attempts = max(0, MAX_2FA_ATTEMPTS - current_attempts)
            
            if remaining_attempts == 0:
                session.pop('pending_user_id', None)
                session.pop('pending_user_login', None)
                session.pop('pending_user_role', None)
                session.pop('twofa_code_generated_at', None)
                return render_template("2fa.html", 
                                     error=f"Неверный код. Аккаунт временно заблокирован на {BLOCK_DURATION_MINUTES} минут.",
                                     blocked=True)
            else:
                return render_template("2fa.html", 
                                     error=f"Неверный код подтверждения. Осталось попыток: {remaining_attempts}",
                                     remaining_attempts=remaining_attempts)

def get_user():
    token = request.cookies.get('token')
    if not token:
        return None
    try:
        data = jwt.decode(token, 'secret', algorithms=['HS256'])
        return data
    except jwt.ExpiredSignatureError:
        return None
    except jwt.InvalidTokenError:
        return None
    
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
    
    if not header_note or not text_note:
        return redirect(url_for('profile_page'))
    
    conn = get_db()
    cur = conn.cursor()

    cur.execute("INSERT INTO notes (note_header, text_of_note, owner_note) VALUES (%s,%s,%s)",
                (header_note, text_note, user_id))
    conn.commit()

    cur.close()
    conn.close() 
    return redirect(url_for('profile_page'))

@app.route('/get-notes')
def get_note():
    user_id = request.args.get('user_id')
    
    user_cookie = get_user()
    
    if not user_cookie or int(user_id) != user_cookie.get('id'):
        return '403'
    
    conn = get_db()
    cur = conn.cursor()
    
    cur.execute("SELECT id_note, note_header, text_of_note, owner_note FROM notes WHERE owner_note = %s", (user_id,))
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
    return jsonify(notes)

@app.route("/admin/attempts")
def admin_attempts():
    user = get_user()
    if not user or user.get('role') != 'admin':
        return "Доступ запрещен", 403
    
    attempts_data = {}
    for login, attempts in twofa_attempts.items():
        attempts_data[login] = {
            'attempts_count': len(attempts),
            'last_attempt': attempts[-1].strftime('%Y-%m-%d %H:%M:%S') if attempts else None
        }
    
    return jsonify(attempts_data)

if __name__ == '__main__':
    print("=" * 60)
    print("Защита от брутфорса 2FA активирована:")
    print(f"  - Максимум попыток: {MAX_2FA_ATTEMPTS}")
    print(f"  - Время блокировки: {BLOCK_DURATION_MINUTES} минут")
    print(f"  - Время жизни кода: {TWOFA_CODE_LIFETIME} секунд")
    print("=" * 60)
    app.run(debug=True, host='0.0.0.0', port=5000)