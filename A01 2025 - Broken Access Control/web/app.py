from flask import Flask, render_template, request, redirect, make_response, url_for
import jwt
import psycopg2
import bcrypt
from functools import wraps

def get_db():
    conn = psycopg2.connect(host='localhost', port='5432',database='BAC',user='BAC',password='BAC')
    return conn

app = Flask(__name__)




#jwt = JWTManager(app)  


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
            return "Неверный логин или пароль"
        
        user_id, user, password_hash, role = user

        if bcrypt.checkpw(password.encode('UTF-8'), password_hash.encode('UTF-8')):
            
            
            token = jwt.encode({'id':user_id,  'user': user,"exp": 1874352111},'secret', 'HS256')

            response = make_response(redirect(url_for('profile_page')))
            response.set_cookie('token', token)
    
            return response
        else:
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
    return render_template("profile.html")

@app.route('/create-note', methods=['POST'])
def create_note():
    user = get_user()
    if not user:
        return redirect(url_for('login_page'))
    user_id = user.get('id')

    text_note = "Тестовая записка"
    print("=======Проверка типа данных=======")
    print(user)
    print(user_id)
    print(type(user_id))
    conn = get_db()
    cur = conn.cursor()

    cur.execute("INSERT INTO notes (text_of_note, owner_note) VALUES (%s,%s)",(text_note, user_id))
    conn.commit()

    cur.close()
    conn.close() 
    return "Успешно"

if __name__ == '__main__':
    app.run()