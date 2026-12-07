import os
from flask import Flask, render_template, request, redirect, make_response, url_for, jsonify
from flask_cors import CORS
import jwt
import psycopg2
import bcrypt
from functools import wraps
from collections import defaultdict
import logging


failed_logins = defaultdict(int)

def record_failed_login(username):
    failed_logins[username] += 1
    if failed_logins[username] >= 5:
        logging.critical('ALERT: 5 or more failed logins for %s', username)

logging.basicConfig(
    stream=__import__('sys').stdout,
    level=logging.INFO,
    format='%(asctime)s - %(levelname)s - %(message)s'
)





    






def get_db():
    conn = psycopg2.connect(host=os.environ.get('DB_HOST', 'db'), port=5432, database='a09_fixed', user=os.environ.get('DB_USER', 'BAC'), password=os.environ.get('DB_PASSWORD', 'BAC'))
    return conn

app = Flask(__name__)
CORS(app)
def token_required(f):
    @wraps(f)
    def decorated(*args, **kwargs):
        token = request.cookies.get('jwt_token')
        if not token:
            return redirect(url_for(""))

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
        hash_password = bcrypt.hashpw(password.encode('utf-8'),bcrypt.gensalt(rounds=10, prefix=b'2a'))
        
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

            logging.warning('Failed login - username: %s', username)
            record_failed_login(username)

            return "Неверный логин или пароль"
        
        user_id, user, password_hash, role = user

        if bcrypt.checkpw(password.encode('UTF-8'), password_hash.encode('UTF-8')):
            
            
            token = jwt.encode({'id':user_id,  'user': user,"exp": 1874352111},'secret', 'HS256')

            response = make_response(redirect(url_for('profile_page')))
            response.set_cookie('token', token, httponly=False)
    
            return response
        else:
            record_failed_login(username)
            return redirect("/login")

def get_user():
    token = request.cookies.get('token')
    if not token:
        return None
    print(token)
    try:
        data = jwt.decode(token, 'secret', 'HS256')
        print(data)
        return data
    except:
        return None
    
@app.route("/profile")
def profile_page():
    user = get_user()
    print(user)
    if not user:
        return redirect(url_for('login_page'))
    print(user.get('user'))

    return render_template("profile.html", user = user.get('user'), user_id = user.get('id'))

@app.route('/create-note', methods=['POST'])
def create_note():
    user = get_user()
    if not user:
        return redirect(url_for('login_page'))
    user_id = user.get('id')

    header_note = request.form.get('noteTitle')
    text_note = request.form.get('noteContent')
    

    print("=======Проверка данных=======")
    print(header_note, text_note)
    conn = get_db()
    cur = conn.cursor()

    cur.execute("INSERT INTO notes (note_header, text_of_note, owner_note) VALUES (%s,%s,%s)",(header_note,text_note, user_id))
    conn.commit()

    cur.close()
    conn.close() 
    return redirect(url_for('profile_page'))

@app.route('/get-notes')
def get_note():
    user_id = request.args.get('user_id')
    
    user_cookie_id = get_user()

    print("=======================================================================================",user_id, user_cookie_id)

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
            'id':row[0],
            'note_header':row[1],
            'text_of_note':row[2],
            'owner_note':row[3]
        })
    return notes
    


if __name__ == '__main__':
    app.run()