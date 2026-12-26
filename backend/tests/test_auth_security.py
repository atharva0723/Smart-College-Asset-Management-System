import unittest
from types import SimpleNamespace
from unittest.mock import patch

from fastapi import HTTPException

from app.controllers import auth_controller
from app.password_hash import hash_password, verify_password
from app.schemas.auth import LoginRequest


class PasswordHashTests(unittest.TestCase):
    @classmethod
    def setUpClass(cls) -> None:
        cls.password = "a-secure-test-password"
        cls.encoded_hash = hash_password(cls.password)

    def test_hash_does_not_store_the_password_and_verifies(self) -> None:
        self.assertNotIn(self.password, self.encoded_hash)
        self.assertTrue(verify_password(self.password, self.encoded_hash))
        self.assertFalse(verify_password("incorrect-password", self.encoded_hash))

    def test_malformed_hash_is_rejected(self) -> None:
        self.assertFalse(verify_password(self.password, "not-a-password-hash"))


class AuthenticationControllerTests(unittest.TestCase):
    @classmethod
    def setUpClass(cls) -> None:
        cls.admin_password = "a-secure-test-password"
        cls.settings = SimpleNamespace(
            admin_id="pcu-admin",
            admin_password_hash=hash_password(cls.admin_password),
        )

    def test_successful_login_starts_admin_session(self) -> None:
        request = SimpleNamespace(session={})
        credentials = LoginRequest(
            admin_id="pcu-admin", password=self.admin_password
        )
        with patch.object(auth_controller, "get_settings", return_value=self.settings):
            self.assertEqual(auth_controller.login(request, credentials), {"is_admin": True})
        self.assertIs(request.session["is_admin"], True)

    def test_invalid_credentials_do_not_start_a_session(self) -> None:
        with patch.object(auth_controller, "get_settings", return_value=self.settings):
            for credentials in (
                LoginRequest(admin_id="wrong-admin", password=self.admin_password),
                LoginRequest(admin_id="pcu-admin", password="wrong-password"),
            ):
                request = SimpleNamespace(session={})
                with self.assertRaises(HTTPException) as raised:
                    auth_controller.login(request, credentials)
                self.assertEqual(raised.exception.status_code, 401)
                self.assertFalse(request.session)

    def test_admin_dependency_rejects_missing_session(self) -> None:
        with self.assertRaises(HTTPException) as raised:
            auth_controller.require_admin(SimpleNamespace(session={}))
        self.assertEqual(raised.exception.status_code, 401)


if __name__ == "__main__":
    unittest.main()
