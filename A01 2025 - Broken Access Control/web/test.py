import jwt


encoded_jwt = jwt.encode({"some": "payload"}, "secret", algorithm="HS256")

print(jwt.decode(encoded_jwt, "secret", algorithms=["HS256"])
)
                         