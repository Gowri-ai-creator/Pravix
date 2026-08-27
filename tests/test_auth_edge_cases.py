"""
PRAVIX Test Suite — Auth Security Edge Cases & JWT Handling

Tests:
- Expired JWT token validation
- Tampered signature JWT token validation
- Malformed token strings
- Missing token headers
- Password hashing and invalid password checks
- Non-existent user payload in JWT token
"""

import pytest
from datetime import timedelta
from jose import jwt
from fastapi import HTTPException

from backend.app.core.config import settings
from backend.app.core import security


def test_expired_jwt_token_rejected():
    """Tokens created in the past (expired) must fail verification with 401."""
    past_delta = timedelta(minutes=-10)
    expired_token = security.create_access_token(data={"sub": "1", "role": "doctor"}, expires_delta=past_delta)

    with pytest.raises(HTTPException) as exc_info:
        security.verify_token(expired_token)
    assert exc_info.value.status_code == 401
    assert "Could not validate credentials" in exc_info.value.detail


def test_tampered_signature_token_rejected():
    """A JWT token signed with an invalid secret key must be rejected with 401."""
    tampered_token = jwt.encode(
        {"sub": "1", "role": "doctor"},
        "WRONG_SECRET_KEY_12345",
        algorithm=settings.ALGORITHM
    )

    with pytest.raises(HTTPException) as exc_info:
        security.verify_token(tampered_token)
    assert exc_info.value.status_code == 401


def test_malformed_token_string_rejected():
    """Garbage text as token must raise 401."""
    with pytest.raises(HTTPException) as exc_info:
        security.verify_token("invalid.token.string.here")
    assert exc_info.value.status_code == 401


def test_password_hash_and_verify():
    """Verify password hashing produces matching bcrypt verifications."""
    raw_pw = "DoctorSecurePass2026!"
    hashed = security.get_password_hash(raw_pw)

    assert security.verify_password(raw_pw, hashed) is True
    assert security.verify_password("wrong_password", hashed) is False


def test_get_current_user_no_token(db_session):
    """Calling get_current_user with None token must raise 401."""
    with pytest.raises(HTTPException) as exc_info:
        security.get_current_user(token=None, db=db_session)
    assert exc_info.value.status_code == 401
    assert "Not authenticated" in exc_info.value.detail


def test_get_current_user_missing_sub(db_session):
    """Token missing the 'sub' claim must raise 401."""
    token_no_sub = security.create_access_token(data={"role": "doctor"})
    with pytest.raises(HTTPException) as exc_info:
        security.get_current_user(token=token_no_sub, db=db_session)
    assert exc_info.value.status_code == 401
    assert "Invalid token payload" in exc_info.value.detail


def test_get_current_user_nonexistent_user(db_session):
    """Token with a sub pointing to a non-existent DB user ID must raise 401."""
    token_bad_user = security.create_access_token(data={"sub": "99999", "role": "doctor"})
    with pytest.raises(HTTPException) as exc_info:
        security.get_current_user(token=token_bad_user, db=db_session)
    assert exc_info.value.status_code == 401
    assert "User not found" in exc_info.value.detail
