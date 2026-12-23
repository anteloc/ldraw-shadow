from pathlib import Path

import pytest

from ldraw_shadow.library import open_parts

ROOT = Path(__file__).resolve().parents[1]
LDRAW = ROOT / "data" / "ldraw"
OFFICIAL_SHADOW = ROOT / "data" / "offLibShadow"


@pytest.fixture(scope="session")
def ldraw_dir():
    if not (LDRAW / "parts").is_dir():
        pytest.skip("data/ldraw is required")
    return LDRAW


@pytest.fixture(scope="session")
def official_shadow():
    if not (OFFICIAL_SHADOW / "parts").is_dir():
        pytest.skip("data/offLibShadow is required")
    return OFFICIAL_SHADOW


@pytest.fixture(scope="session")
def parts(ldraw_dir, official_shadow):
    """Official library plus the untouched official shadow library."""
    return open_parts(ldraw_dir, shadows=[official_shadow])


@pytest.fixture
def fixtures():
    return Path(__file__).parent / "fixtures"
