import os

os.environ["GEMSTONE_MOCK"] = "1"

import pytest  # noqa: E402

from gemstone._backend import SIM  # noqa: E402


@pytest.fixture(autouse=True)
def _clean_board():
    SIM.reset()
    yield
    SIM.reset()
