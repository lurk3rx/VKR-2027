import requests
from flask import Flask, request, Response

app = Flask(__name__)

# Простой SSRF-эндпоинт без внешних зависимостей
@app.route('/fetch')
def fetch_url():
    url = request.args.get('url')
    if not url:
        return "No URL provided", 400
    
    try:
        response = requests.get(url, timeout=5, allow_redirects=True)
        return Response(
            response.content,
            content_type=response.headers.get('Content-Type', 'text/plain')
        )
    except Exception as e:
        return f"Error: {e}", 500

# Эндпоинт для тестирования доступа к внутренним ресурсам
@app.route('/test')
def test():
    return """
    <h1>SSRF Test Service</h1>
    <p>Try accessing:</p>
    <ul>
        <li><a href="/fetch?url=http://localhost:5000/admin">/fetch?url=http://localhost:5000/admin</a></li>
        <li><a href="/fetch?url=http://169.254.169.254/latest/meta-data/">AWS metadata</a></li>
        <li><a href="/fetch?url=http://127.0.0.1:22">Internal SSH</a></li>
        <li><a href="/fetch?url=file:///etc/passwd">Local file (if supported)</a></li>
    </ul>
    """