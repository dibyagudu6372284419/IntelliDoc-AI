
from pwdlib import PasswordHash
import jwt
from datetime import datetime, timedelta, timezone

# Password hashing
password_hash = PasswordHash.recommended()


# Hash a password before saving it
def hash_password(password: str) -> str:
    return password_hash.hash(password)


# Verify login password
def verify_password(
    plain_password: str,
    hashed_password: str
) -> bool:
    return password_hash.verify(
        plain_password,
        hashed_password
    )


# JWT configuration
SECRET_KEY = "yNNWAgQ0_UADBVKu0ofqWdFDp_Xu--JCjU8cIB9Cl4o"
ALGORITHM = "HS256"
ACCESS_TOKEN_EXPIRE_MINUTES = 60


# Generate login token
def create_access_token(user_id: int) -> str:

    expire = datetime.now(timezone.utc) + timedelta(
        minutes=ACCESS_TOKEN_EXPIRE_MINUTES
    )

    payload = {
        "sub": str(user_id),
        "exp": expire
    }

    token = jwt.encode(
        payload,
        SECRET_KEY,
        algorithm=ALGORITHM
    )

    return token


# Verify login token
def verify_access_token(token: str):

    try:
        payload = jwt.decode(
            token,
            SECRET_KEY,
            algorithms=[ALGORITHM]
        )

        return int(payload["sub"])

    except (jwt.InvalidTokenError, KeyError, ValueError):
        return None
