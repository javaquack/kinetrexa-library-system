import datetime
import hashlib
import logging
from typing import Optional
from jose import jwt, JWTError
from passlib.context import CryptContext
from config.settings import settings
from core.exceptions import AuthenticationException

logger = logging.getLogger(__name__)

# Configure passlib to use bcrypt
pwd_context = CryptContext(schemes=["bcrypt"], deprecated="auto")

class AuthService:
    @staticmethod
    def hash_password(password: str) -> str:
        """Hash a plaintext password using bcrypt. Fall back to pbkdf2 ifbcrypt fails."""
        try:
            return pwd_context.hash(password)
        except Exception as e:
            logger.warning(f"Passlib hashing failed, falling back to hashlib PBKDF2: {e}")
            # Fallback to standard python hashlib pbkdf2
            salt = hashlib.sha256(settings.SECRET_KEY.encode()).digest()
            key = hashlib.pbkdf2_hmac("sha256", password.encode(), salt, 100000)
            return f"pbkdf2_sha256${100000}${salt.hex()}${key.hex()}"

    @staticmethod
    def verify_password(plain_password: str, hashed_password: str) -> bool:
        """Verify a plaintext password against its hash."""
        if hashed_password.startswith("pbkdf2_sha256$"):
            try:
                parts = hashed_password.split("$")
                iterations = int(parts[1])
                salt = bytes.fromhex(parts[2])
                original_key = bytes.fromhex(parts[3])
                key = hashlib.pbkdf2_hmac("sha256", plain_password.encode(), salt, iterations)
                return key == original_key
            except Exception as e:
                logger.error(f"Fallback password verification failed: {e}")
                return False
        try:
            return pwd_context.verify(plain_password, hashed_password)
        except Exception as e:
            logger.warning(f"Passlib verification failed, trying fallback comparison: {e}")
            # Let's try hashing the plain password with fallback to see if it matches
            fallback_hash = AuthService.hash_password(plain_password)
            if fallback_hash.startswith("pbkdf2_sha256$"):
                return AuthService.verify_password(plain_password, hashed_password)
            return False

    @staticmethod
    def create_access_token(data: dict, expires_delta: Optional[datetime.timedelta] = None) -> str:
        """Generate a new JWT access token."""
        to_encode = data.copy()
        if expires_delta:
            expire = datetime.datetime.utcnow() + expires_delta
        else:
            expire = datetime.datetime.utcnow() + datetime.timedelta(minutes=settings.ACCESS_TOKEN_EXPIRE_MINUTES)
        to_encode.update({"exp": expire})
        try:
            encoded_jwt = jwt.encode(to_encode, settings.SECRET_KEY, algorithm=settings.ALGORITHM)
            return encoded_jwt
        except Exception as e:
            raise AuthenticationException(f"Failed to generate access token: {e}")

    @staticmethod
    def verify_access_token(token: str) -> dict:
        """Verify the JWT token and return the payload."""
        try:
            payload = jwt.decode(token, settings.SECRET_KEY, algorithms=[settings.ALGORITHM])
            # Check for email in payload
            if "sub" not in payload:
                raise AuthenticationException("Invalid token payload: subject missing")
            return payload
        except JWTError as e:
            raise AuthenticationException(f"Invalid or expired token: {e}")
