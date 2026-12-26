import base64
import binascii
import getpass
import hashlib
import secrets

SCRYPT_N = 2**15
SCRYPT_R = 8
SCRYPT_P = 1
SCRYPT_KEY_LENGTH = 64


def _decode_password_hash(encoded_hash: str) -> tuple[bytes, bytes] | None:
    parts = encoded_hash.split("$")
    if (
        len(parts) != 6
        or parts[0] != "scrypt"
        or parts[1:4] != [str(SCRYPT_N), str(SCRYPT_R), str(SCRYPT_P)]
    ):
        return None

    try:
        salt = base64.b64decode(parts[4], altchars=b"-_", validate=True)
        expected_key = base64.b64decode(parts[5], altchars=b"-_", validate=True)
    except (ValueError, TypeError, binascii.Error):
        return None

    if len(salt) != 16 or len(expected_key) != SCRYPT_KEY_LENGTH:
        return None
    return salt, expected_key


def is_supported_password_hash(encoded_hash: str) -> bool:
    return _decode_password_hash(encoded_hash) is not None


def hash_password(password: str) -> str:
    if not password:
        raise ValueError("Password must not be empty.")

    salt = secrets.token_bytes(16)
    derived_key = hashlib.scrypt(
        password.encode("utf-8"),
        salt=salt,
        n=SCRYPT_N,
        r=SCRYPT_R,
        p=SCRYPT_P,
        dklen=SCRYPT_KEY_LENGTH,
        maxmem=64 * 1024 * 1024,
    )
    salt_text = base64.urlsafe_b64encode(salt).decode("ascii")
    key_text = base64.urlsafe_b64encode(derived_key).decode("ascii")
    return (
        f"scrypt${SCRYPT_N}${SCRYPT_R}${SCRYPT_P}"
        f"${salt_text}${key_text}"
    )


def verify_password(password: str, encoded_hash: str) -> bool:
    decoded_hash = _decode_password_hash(encoded_hash)
    if decoded_hash is None:
        return False
    salt, expected_key = decoded_hash

    try:
        actual_key = hashlib.scrypt(
            password.encode("utf-8"),
            salt=salt,
            n=SCRYPT_N,
            r=SCRYPT_R,
            p=SCRYPT_P,
            dklen=SCRYPT_KEY_LENGTH,
            maxmem=64 * 1024 * 1024,
        )
    except (ValueError, TypeError, UnicodeEncodeError, binascii.Error):
        return False

    return secrets.compare_digest(actual_key, expected_key)


def main() -> None:
    password = getpass.getpass("New admin password: ")
    confirmation = getpass.getpass("Confirm admin password: ")
    if not password or password != confirmation:
        raise SystemExit("Passwords must match and must not be empty.")
    print(hash_password(password))


if __name__ == "__main__":
    main()
