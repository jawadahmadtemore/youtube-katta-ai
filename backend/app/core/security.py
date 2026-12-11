"""JWT, password hashing and Fernet token encryption. No hardcoded secrets."""
import base64, hashlib
from datetime import datetime, timedelta, timezone
from jose import JWTError, jwt
from passlib.context import CryptContext
from cryptography.fernet import Fernet
from .config import settings

pwd_context = CryptContext(schemes=["bcrypt"], deprecated="auto")

def hash_password(password: str) -> str:
    return pwd_context.hash(password)
def verify_password(plain: str, hashed: str) -> bool:
    return pwd_context.verify(plain, hashed)
def create_access_token(subject: str, expires_minutes: int | None = None, extra: dict | None = None) -> str:
    exp = datetime.now(timezone.utc) + timedelta(minutes=expires_minutes or settings.access_token_expire_minutes)
    payload = {"sub": str(subject), "exp": exp, **(extra or {})}
    return jwt.encode(payload, settings.secret_key, algorithm=settings.algorithm)
def decode_token(token: str) -> dict | None:
    try:
        return jwt.decode(token, settings.secret_key, algorithms=[settings.algorithm])
    except JWTError:
        return None

def _fernet() -> Fernet:
    key = settings.encryption_key
    if not key:
        # Deterministic dev-only fallback derived from secret_key; production must set ENCRYPTION_KEY.
        raw = hashlib.sha256(settings.secret_key.encode()).digest()
        key = base64.urlsafe_b64encode(raw).decode()
    return Fernet(key.encode() if isinstance(key, str) else key)
def encrypt_token(value: str) -> str:
    return _fernet().encrypt(value.encode()).decode()
def decrypt_token(value: str) -> str:
    return _fernet().decrypt(value.encode()).decode()
