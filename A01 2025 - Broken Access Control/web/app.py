from flask import Flask, render_template, request, redirect
import psycopg2
import bcrypt

def get_db():
    conn = psycopg2.connect(host='localhost', port='5432',database='BAC',user='BAC',password='BAC')
    return conn



app = Flask(__name__)

@app.route("/")
def home():
    return render_template("index.html")

@app.route("/login")
def login_page():
    return render_template("login.html")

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
        return f"{username} и {password}"

if __name__ == '__main__':
    app.run()