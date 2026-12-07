import importlib.util
import os
import re
from pathlib import Path
from flask import Flask, render_template_string, send_file
from werkzeug.middleware.dispatcher import DispatcherMiddleware
from jinja2 import FileSystemLoader
from werkzeug.debug import DebuggedApplication

MODE = os.environ.get('APP_MODE', 'vuln')
ROOT = Path(__file__).resolve().parent.parent
CATEGORIES = [
    ('A01', 'Broken Access Control'),
    ('A02', 'Security Misconfiguration'),
    ('A03', 'Software Supply Chain Failures'),
    ('A04', 'Cryptographic Failures'),
    ('A05', 'Injection'),
    ('A06', 'Insecure Design'),
    ('A07', 'Authentication Failures'),
    ('A08', 'Software or Data Integrity Failures'),
    ('A09', 'Security Logging and Alerting Failures'),
    ('A10', 'Mishandling of Exceptional Conditions'),
]
ACTIVE = {f'A{i:02d}' for i in range(1, 11)}
landing = Flask('owasp_landing')
LANDING_HTML = '<!DOCTYPE html>\n<html lang="ru">\n<head>\n    <meta charset="UTF-8">\n    <meta name="viewport" content="width=device-width, initial-scale=1">\n    <title>OWASP Top 10:2025 — {{ \'Уязвимые приложения\' if mode == \'vuln\' else \'Исправленные приложения\' }}</title>\n    <link href="https://fonts.googleapis.com/css2?family=Inter:wght@400;500;600;700;800&display=swap" rel="stylesheet">\n    <style>\n        :root { --accent: #892422; --hover: #a02e2a; --text: #272727; --soft: #727272; }\n        * { box-sizing: border-box; }\n        body { margin: 0; background: #fafafa; color: var(--text); font-family: \'Inter\', Arial, sans-serif; min-height: 100vh; }\n        .top-bar { background: var(--accent); min-height: 70px; display: flex; align-items: center; }\n        .container { width: 100%; max-width: 1200px; margin: 0 auto; padding: 0 20px; }\n        .header-inner { position: relative; display: flex; align-items: center; justify-content: space-between; gap: 18px; }\n        .logo { height: 40px; width: auto; display: block; }\n        .owasp-text { position: absolute; left: 50%; transform: translateX(-50%); color: white; font-size: 24px; font-weight: 700; text-align: center; white-space: nowrap; }\n        .header-side { margin-left: auto; color: #fff; font-size: 12px; font-weight: 700; letter-spacing: .06em; border: 1px solid #ffffff78; border-radius: 9px; padding: 8px 12px; }\n        main { max-width: 1200px; margin: 0 auto; padding: 52px 20px 64px; }\n        .intro { background: #fff; border-radius: 24px; padding: 34px 40px; box-shadow: 0 10px 30px rgba(0,0,0,.07); margin-bottom: 32px; }\n        .eyebrow { color: var(--accent); font-size: 12px; font-weight: 800; letter-spacing: .14em; text-transform: uppercase; }\n        h1 { color: var(--accent); font-size: clamp(26px, 3.5vw, 38px); margin: 12px 0; line-height: 1.17; }\n        .description { color: #606060; font-size: 15px; line-height: 1.65; margin: 0 0 24px; max-width: 800px; }\n        .actions { display: flex; align-items: center; gap: 12px; flex-wrap: wrap; }\n        .switch { display: inline-flex; text-decoration: none; color: #fff; background: var(--accent); border-radius: 12px; padding: 12px 20px; font-size: 14px; font-weight: 700; transition: .2s; }\n        .switch:hover { background: #6b1b19; transform: translateY(-2px); }\n        .switch-secondary { background: transparent; color: var(--accent); border: 2px solid var(--accent); padding: 10px 18px; }\n        .switch-secondary:hover { color: #fff; background: var(--accent); }\n        .section-title { color: var(--accent); font-size: 21px; font-weight: 800; margin: 0 0 20px; }\n        .grid { display: grid; grid-template-columns: repeat(2, minmax(0, 1fr)) !important; gap: 20px; }\n        .card { display: flex; flex-direction: column; align-items: flex-start; text-decoration: none; background: var(--accent); color: white; border-radius: 15px; min-height: 176px; padding: 24px; transition: transform .2s, background-color .2s, box-shadow .2s; }\n        a.card:hover { transform: translateY(-5px); background: var(--hover); box-shadow: 0 12px 25px rgba(137,36,34,.19); }\n        .code { font-size: 30px; font-weight: 800; line-height: 1.1; }\n        .category-name { font-size: 15px; font-weight: 600; line-height: 1.5; margin-top: 12px; }\n        .card-bottom { margin-top: auto; padding-top: 16px; font-size: 13px; font-weight: 600; color: #ffffffd9; }\n        .card.disabled { background: #eee; border: 2px dashed #c8c8c8; color: #747474; cursor: not-allowed; }\n        .card.disabled .card-bottom { color: #8e8e8e; }\n        footer { color: #777; font-size: 13px; padding: 20px 0 0; line-height: 1.6; }\n        @media (max-width: 850px) { .grid { grid-template-columns: repeat(2,minmax(0,1fr)); } .owasp-text { position: static; transform: none; font-size: 18px; } .header-side { display: none; } }\n        @media (max-width: 580px) { .header-inner { flex-wrap: wrap; padding-top: 12px; padding-bottom: 12px; } .owasp-text { font-size: 15px; text-align: right; } .logo { height: 32px; } main { padding-top: 28px; } .intro { padding: 24px; } .grid { grid-template-columns: 1fr !important; gap: 14px; } .card { min-height: 134px; padding: 20px; } }\n    </style>\n</head>\n<body>\n    <header class="top-bar">\n        <div class="container header-inner">\n            <a href="/" aria-label="OWASP Top 10 — главная"><img src="/assets/logo.png" alt="Логотип" class="logo"></a>\n            <span class="owasp-text">OWASP TOP 10:2025</span>\n\n        </div>\n    </header>\n    <main>\n\n        <h2 class="section-title">Категории уязвимостей</h2>\n        <div class="grid">\n            {% for code, label in categories %}\n                {% if code in active %}\n                    <a class="card" href="/{{ code }}/" aria-label="Открыть {{ code }} — {{ label }}">\n                        <span class="code">{{ code }}</span>\n                        <span class="category-name">{{ label }}</span>\n                        <span class="card-bottom">Открыть приложение →</span>\n                    </a>\n                {% else %}\n                    <div class="card disabled" aria-disabled="true">\n                        <span class="code">{{ code }}</span>\n                        <span class="category-name">{{ label }}</span>\n                        <span class="card-bottom">В разработке</span>\n                    </div>\n                {% endif %}\n            {% endfor %}\n        </div>\n        \n    </main>\n</body>\n</html>'

@landing.get('/')
def home():
    return render_template_string(LANDING_HTML, mode=MODE, categories=CATEGORIES, active=ACTIVE)

@landing.get('/assets/logo.png')
def logo():
    return send_file(ROOT / 'modules' / MODE / 'A01' / 'static' / 'images' / 'Logo.png', mimetype='image/png')

@landing.get('/health')
def health():
    return {'status': 'ok', 'mode': MODE}


def load_app(code):
    folder = ROOT / 'modules' / MODE / code
    path = folder / (folder / 'ENTRY').read_text().strip()
    spec = importlib.util.spec_from_file_location(f'owasp_{MODE}_{code}', path)
    module = importlib.util.module_from_spec(spec)
    spec.loader.exec_module(module)
    app = module.app
    
    
    
    app.root_path = str(folder.resolve())
    app.template_folder = str((folder / 'templates').resolve())
    app.static_folder = str((folder / 'static').resolve()) if (folder / 'static').is_dir() else None
    app.jinja_loader = FileSystemLoader(app.template_folder)
    app.config['APPLICATION_ROOT'] = f'/{code}'
    if code == 'A02' and MODE == 'vuln':
        
        
        
        
        app.config['DEBUG'] = True
        app.config['PROPAGATE_EXCEPTIONS'] = True
        app.wsgi_app = DebuggedApplication(app.wsgi_app, evalex=False)
    app.config['SESSION_COOKIE_PATH'] = f'/{code}'
    app.config['SESSION_COOKIE_NAME'] = f'owasp_{MODE}_{code}_session' if code not in {'A04','A06'} else app.config.get('SESSION_COOKIE_NAME', 'session')
    
    if MODE == 'fixed':
        app.config['SESSION_COOKIE_HTTPONLY'] = True
    @app.after_request
    def scope_cookies(response):
        
        loc = response.headers.get('Location')
        if loc and loc.startswith('/') and not loc.startswith('//') and not loc.startswith(f'/{code}/'):
            response.headers['Location'] = f'/{code}' + loc
        cookies = response.headers.getlist('Set-Cookie')
        if cookies:
            response.headers.remove('Set-Cookie')
            for cookie in cookies:
                cookie = re.sub(r'(?i)(;\s*Path=)/(?=;|$)', r'\g<1>/' + code, cookie)
                response.headers.add('Set-Cookie', cookie)
        return response
    return app

application = DispatcherMiddleware(landing, {f'/{code}':load_app(code) for code in ACTIVE})
