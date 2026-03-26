import jwt


encoded_jwt = jwt.encode({"some": "payload", "exp": 1874352111}, "secret", "HS256")
data = jwt.decode(encoded_jwt, "secret", "HS256")
print(type(data.get('some')))
                         