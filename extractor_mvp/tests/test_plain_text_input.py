"""A ``.txt`` file as the paper (2026-12-22, docs/design/DESIGN_narps.md): read as it is, no GROBID
and no pypdf, its whole text the methods section."""

from __future__ import annotations

from pathlib import Path

import pytest

from extractor_mvp import batch
from extractor_mvp.methods_finder import find_methods_section

TEXT = "Brain extraction: BET.\n\nResults\n\nData were smoothed with a 5 mm kernel (café).\n"


def test_a_text_file_is_read_without_a_pdf_reader(
    tmp_path: Path, monkeypatch: pytest.MonkeyPatch
) -> None:
    def refuse(*_a: object, **_k: object) -> None:
        raise AssertionError("a PDF reader was called")

    monkeypatch.setattr(batch, "grobid_text", refuse)
    monkeypatch.setattr(batch, "load_pdf_text", refuse)
    f = tmp_path / "team.txt"
    f.write_text(TEXT, encoding="utf-8")
    text, parser, prov = batch.load_text(f)
    assert (text, parser, prov["text_source"]) == (TEXT, "plain_text", "plain_text")
    assert batch.load_supplement(f)[1] == ""


def test_an_empty_text_file_is_a_failed_parse(tmp_path: Path) -> None:
    f = tmp_path / "team.txt"
    f.write_text("\n", encoding="utf-8")
    assert batch.load_text(f)[1] == "failed"


def test_the_whole_text_is_the_methods_section_and_not_a_fallback() -> None:
    got = find_methods_section(TEXT, text_source="plain_text")
    assert (got.text, got.found_via, got.suspicious) == (TEXT, "whole_text", False)
    # control: the same text from a PDF has no methods heading
    assert find_methods_section(TEXT).found_via == "fallback_full_text"
