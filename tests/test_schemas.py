import pytest
from pydantic import ValidationError

from openpackage.schemas import ReleaseCreate


@pytest.mark.parametrize("version", ["0.1.0", "2.4.1-rc.2", "1.0.0+build.17"])
def test_release_accepts_semver(version: str) -> None:
    assert ReleaseCreate(version=version).version == version


@pytest.mark.parametrize("version", ["1.0", "01.0.0", "1.0.0-01", "v1.0.0"])
def test_release_rejects_non_semver(version: str) -> None:
    with pytest.raises(ValidationError):
        ReleaseCreate(version=version)
