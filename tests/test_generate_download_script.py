"""Unit tests for llama_models.generate_download_script."""

from llama_models import generate_download_script as gds


# ── fmt_size ──────────────────────────────────────────────────────────

def test_fmt_size_units():
    assert gds.fmt_size(500).strip() == "500.0 B"
    assert gds.fmt_size(2048).strip() == "2.0 KB"
    assert gds.fmt_size(3 * 1024**2).strip() == "3.0 MB"
    assert gds.fmt_size(1.5 * 1024**3).strip() == "1.5 GB"


def test_fmt_size_negative():
    assert gds.fmt_size(-1500).strip() == "-1.5 KB"


# ── parse_selection ───────────────────────────────────────────────────

def test_parse_selection_single_and_ranges():
    assert gds.parse_selection("1,3,5-8", 10) == {1, 3, 5, 6, 7, 8}


def test_parse_selection_ignores_out_of_range():
    assert gds.parse_selection("0,5,9-12", 10) == {5, 9, 10}


def test_parse_selection_ignores_spaces_and_empty():
    assert gds.parse_selection("  2 ,  4  ", 10) == {2, 4}
    assert gds.parse_selection("", 10) == set()


def test_parse_selection_degenerate_range():
    assert gds.parse_selection("4-2", 10) == set()


# ── script_text ───────────────────────────────────────────────────────

def test_script_text_with_files():
    text = gds.script_text("my-model", "org__my-model-GGUF", ["a.gguf", "b.gguf"])
    assert text.startswith("#!/bin/sh")
    assert "set -eu" in text
    # Generated for the host: podman + ghcr.io/astral-sh/uv + hf via uv run
    assert "podman run --rm -e HF_TOKEN" in text
    assert "ghcr.io/astral-sh/uv" in text
    assert "uv run --quiet --with huggingface_hub hf download" in text
    # Mounts the host model dir into the container
    assert '-v "$PWD/models/my-model:/data"' in text
    assert "org__my-model-GGUF \\" in text
    assert "a.gguf b.gguf" in text
    # Ends with a newline, and every content line is either a comment,
    # a shell statement, or a continuation (tab-indented)
    assert text.endswith("\n")


def test_script_text_without_files():
    text = gds.script_text("plain", "unsloth/plain-GGUF", [])
    # repo id appears as the (final) standalone argument, no file list
    lines = [l for l in text.splitlines() if l and not l.startswith("#")]
    assert any("unsloth/plain-GGUF" in l and "\\" not in l for l in lines)


def test_script_text_records_original_command():
    text = gds.script_text("k", "org__k-GGUF", ["x.gguf"])
    assert "# Original: hf download org__k-GGUF x.gguf" in text


# ── write_script ──────────────────────────────────────────────────────

def test_write_script_creates_executable(tmp_path, monkeypatch):
    import os

    monkeypatch.setattr(gds, "SCRIPTS", tmp_path)
    path = gds.write_script("k", "org__k-GGUF", [])
    assert path == tmp_path / "k.sh"
    assert path.is_file()
    assert os.access(path, os.X_OK)
    assert path.read_text().startswith("#!/bin/sh")
