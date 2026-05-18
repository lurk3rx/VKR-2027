import pickle
import base64
from flask import Flask, request, make_response

app = Flask(__name__)

@app.route('/')
def index():
    # Читаем куку 'settings'
    cookie_data = request.cookies.get('settings')
    if cookie_data:
        # Декодируем из base64 и десериализуем через pickle (ОПАСНО!)
        raw = base64.b64decode(cookie_data)
        user_settings = pickle.loads(raw)
        return f"<h1>Ваши настройки:</h1><pre>{user_settings}</pre>"
    else:
        # Инициализируем настройки по умолчанию
        default_settings = {'theme': 'light', 'lang': 'ru'}
        pickled = pickle.dumps(default_settings)
        encoded = base64.b64encode(pickled).decode()
        resp = make_response("<h1>Настройки сохранены.</h1>")
        resp.set_cookie('settings', encoded)
        return resp

if __name__ == '__main__':
    app.run(debug=True)