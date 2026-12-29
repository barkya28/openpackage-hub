from uuid import uuid4

from openpackage.security import (
    create_access_token,
    create_refresh_token,
    decode_access_token,
    digest_refresh_token,
    hash_password,
    verify_password,
)


def test_password_hash_verifies_only_matching_password() -> None:
    encoded = hash_password("correct horse battery staple")
    assert verify_password("correct horse battery staple", encoded)
    assert not verify_password("different password", encoded)


def test_access_token_round_trips_user_id() -> None:
    user_id = uuid4()
    token, expires_at = create_access_token(user_id)
    assert decode_access_token(token) == user_id
    assert expires_at.tzinfo is not None


def test_refresh_token_is_random_and_only_digest_is_for_storage() -> None:
    first, first_digest, _ = create_refresh_token()
    second, second_digest, _ = create_refresh_token()
    assert first != second
    assert first_digest == digest_refresh_token(first)
    assert second_digest == digest_refresh_token(second)
    assert first_digest != first
