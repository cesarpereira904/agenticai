import os

from cryptography.fernet import Fernet


def _get_fernet() -> Fernet:
    key = os.getenv("CREDENTIAL_ENCRYPTION_KEY")

    if not key:
        raise RuntimeError(
            "CREDENTIAL_ENCRYPTION_KEY is not configured"
        )

    try:
        return Fernet(key.encode())
    except Exception as exc:
        raise RuntimeError(
            "CREDENTIAL_ENCRYPTION_KEY is invalid"
        ) from exc


def encrypt_credentials(data: str) -> str:
    return _get_fernet().encrypt(
        data.encode()
    ).decode()


def decrypt_credentials(data: str) -> str:
    return _get_fernet().decrypt(
        data.encode()
    ).decode()
