import datetime
import os
import sys
import jwt

secret = os.environ.get("JWT_SECRET", "super-secret-demo-key")
mode = sys.argv[1] if len(sys.argv) > 1 else "valid"

now = datetime.datetime.now(datetime.timezone.utc)
if mode == "expired":
    exp = now - datetime.timedelta(minutes=5)
else:
    exp = now + datetime.timedelta(hours=1)

token = jwt.encode({"sub": "user-123", "exp": exp}, secret, algorithm="HS256")
print(token)
