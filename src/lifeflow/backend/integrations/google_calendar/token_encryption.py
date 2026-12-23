"""Google OAuth token encryption utilities."""

from cryptography.fernet import Fernet

from lifeflow.backend.core.config import settings


def get_fernet() -> Fernet:
    """Create a Fernet instance using the configured encryption key."""

    if not settings.token_encryption_key:
        raise ValueError("Token encryption key is not configured.")

    return Fernet(settings.token_encryption_key.encode())


def encrypt_token(token: str) -> str:
    """Encrypt a Google OAuth token."""

    return get_fernet().encrypt(token.encode()).decode()


def decrypt_token(encrypted_token: str) -> str:
    """Decrypt a Google OAuth token."""

    return get_fernet().decrypt(encrypted_token.encode()).decode()
