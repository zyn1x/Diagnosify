"""Explicit invocation only, excluded by normal pytest filename discovery."""

import os

import pytest
from patients.library import medline
from patients.providers import Extracted, Gemini


@pytest.mark.skipif(
    os.getenv("LIVE_MEDLINE") != "1", reason="requires explicit network opt-in"
)
def test_medline():
    assert isinstance(medline("I20.0"), list)


@pytest.mark.skipif(
    os.getenv("LIVE_GEMINI") != "1", reason="requires paid provider opt-in"
)
def test_gemini():
    result = Gemini().generate(
        "Extract only the literal term Cough.", "Synthetic example: Cough", Extracted
    )
    assert result.present == ["Cough"]
