"""Unit tests for llama_models.generate_config."""

import math

import pytest

from llama_models import generate_config as gc


# ── short_name ────────────────────────────────────────────────────────

def test_short_name_strips_org_prefix_and_gguf_suffix():
    assert gc.short_name("unsloth__gemma-4-31B-it-GGUF") == "gemma-4-31B-it"


def test_short_name_without_org_prefix():
    assert gc.short_name("my-model-GGUF") == "my-model"


def test_short_name_plain():
    assert gc.short_name("plain-dir") == "plain-dir"


# ── quant_of ──────────────────────────────────────────────────────────

@pytest.mark.parametrize(
    ("basename", "expected"),
    [
        ("model-Q4_K_M.gguf", "Q4_K_M"),
        ("model-IQ1_M.gguf", "IQ1_M"),
        ("model-UD-Q3_K_S.gguf", "UD-Q3_K_S"),
        ("model-BF16.gguf", "BF16"),
        ("model-F16.gguf", "F16"),
        ("model-MXFP4.gguf", "MXFP4"),
        ("model-8bit-Q8_0-00001-of-00002.gguf", "Q8_0"),
    ],
)
def test_quant_of_known_tags(basename, expected):
    assert gc.quant_of(basename) == expected


def test_quant_of_fallback_sanitizes_basename():
    # No quant tag: full basename (sans .gguf) with odd chars -> '-'
    assert gc.quant_of("my cool model.gguf") == "my-cool-model"


# ── iter_gguf / find_mmproj (need a temp dir) ────────────────────────

def _make_tree(tmp_path: "Path"):
    d = tmp_path / "models" / "m"
    d.mkdir(parents=True)
    for name in (
        "m-00001-of-00002.gguf",
        "m-00002-of-00002.gguf",
        "single.gguf",
        "mmproj-BF16-f16.gguf",
        "mmproj-Q8_0.gguf",
        "mtp-draft.gguf",
        "imatrix.gguf",
    ):
        (d / name).touch()
    (d / ".cache").mkdir()
    (d / ".cache" / "junk.gguf").touch()
    return d


def test_iter_gguf_skips_cache(tmp_path):
    d = _make_tree(tmp_path)
    names = [p.name for p in gc.iter_gguf(d)]
    assert "junk.gguf" not in names
    assert names == sorted(names)
    assert len(names) == 7


def test_find_mmproj_prefers_bf16(tmp_path):
    d = _make_tree(tmp_path)
    assert gc.find_mmproj(d).name == "mmproj-BF16-f16.gguf"


def test_find_mmproj_none(tmp_path):
    d = tmp_path / "empty"
    d.mkdir()
    assert gc.find_mmproj(d) is None


# ── group_shards ──────────────────────────────────────────────────────

def test_group_shards_groups_and_skips(tmp_path, capsys):
    d = _make_tree(tmp_path)
    groups = gc.group_shards(d, {})
    assert groups == [
        {
            "relpath": "m-00001-of-00002.gguf",
            "shards": ["m-00001-of-00002.gguf", "m-00002-of-00002.gguf"],
            "complete": True,
        },
        {"relpath": "single.gguf", "shards": ["single.gguf"], "complete": True},
    ]
    # mmproj/mtp-/imatrix prefixes and .cache are excluded
    assert "single.gguf" in groups[1]["shards"]
    assert capsys.readouterr().err == ""


def test_group_shards_incomplete_warns(tmp_path, capsys):
    d = tmp_path / "models" / "m"
    d.mkdir(parents=True)
    (d / "m-00001-of-00003.gguf").touch()
    (d / "m-00003-of-00003.gguf").touch()
    groups = gc.group_shards(d, {})
    assert groups[0]["complete"] is False
    assert "incomplete shard group" in capsys.readouterr().err


def test_group_shards_exclude_globs(tmp_path):
    d = _make_tree(tmp_path)
    groups = gc.group_shards(d, {"exclude": ["single.gguf"]}, ["m-*.gguf"])
    assert groups == []


# ── resolve_settings ──────────────────────────────────────────────────

def test_resolve_settings_merge_order_and_overrides():
    base = {
        "defaults": {"ctx-size": "4096", "threads": "8"},
        "families": {"gemma": {"ctx-size": "8192", "jinja": True}},
        "models": {},
    }
    machine = {
        "defaults": {"threads": "4"},
        "models": {
            "m": {"ctx-size": "16384",
                  "overrides": [{"match": "*Q4*", "threads": "2"}]},
        },
    }
    model = {"family": "gemma", "numa": True, "repo": "unsloth/m"}

    # meta keys (repo/family/...) must not leak into settings
    s = gc.resolve_settings(base, machine, "m", model, "m-Q4_K_M.gguf")
    assert s["ctx-size"] == "16384"   # machine model beats family
    assert s["threads"] == "2"        # matching override wins last
    assert s["jinja"] is True         # family
    assert s["numa"] is True          # catalog model
    assert "repo" not in s and "family" not in s

    s2 = gc.resolve_settings(base, machine, "m", model, "m-Q8_0.gguf")
    assert s2["threads"] == "4"       # no override match
    assert s2["ctx-size"] == "16384"


def test_resolve_settings_unknown_family_warns(capsys):
    base = {"defaults": {}, "families": {}, "models": {}}
    gc.resolve_settings(base, {}, "m", {"family": "nope"}, "x.gguf")
    assert "unknown family" in capsys.readouterr().err


# ── select_models ─────────────────────────────────────────────────────

CATALOG = {
    "a": {"family": "f1", "serve": True},
    "b": {"family": "f2"},
    "c": {"family": "f1", "serve": False},
}


def test_select_models_all_serveable():
    keys = gc.select_models({"models": CATALOG}, {}, None, None)
    assert keys == ["a", "b"]


def test_select_models_include_filter():
    keys = gc.select_models({"models": CATALOG}, {"include": ["b"]}, None, None)
    assert keys == ["b"]


def test_select_models_include_warns_unknown(capsys):
    gc.select_models({"models": CATALOG}, {"include": ["zzz"]}, None, None)
    assert "unknown model" in capsys.readouterr().err


def test_select_models_model_key_wins():
    keys = gc.select_models({"models": CATALOG}, {}, "c", "f1")
    assert keys == ["c"]  # --model beats --family and serve=False


def test_select_models_model_key_unknown_exits():
    with pytest.raises(SystemExit):
        gc.select_models({"models": CATALOG}, {}, "zzz", None)


def test_select_models_family():
    keys = gc.select_models({"models": CATALOG}, {}, None, "f1")
    assert keys == ["a"]


# ── generate() end-to-end (against a fake repo root) ─────────────────

def test_generate_full_roundtrip(tmp_path, monkeypatch, capsys):
    monkeypatch.setattr(gc, "ROOT", tmp_path)
    key = "org__my-model-GGUF"
    d = tmp_path / "models" / key
    d.mkdir(parents=True)
    shard1 = d / "my-model-Q4_K_M-00001-of-00002.gguf"
    shard2 = d / "my-model-Q4_K_M-00002-of-00002.gguf"
    shard1.write_bytes(b"\0" * 2 * 10**9)  # 2 GB -> ceil 3 GB total
    shard2.write_bytes(b"\0" * 10**9)
    (d / "mmproj-BF16.gguf").touch()

    base = {
        "defaults": {"ctx-size": "4096"},
        "families": {},
        "models": {key: {"family": None}},
    }
    text = gc.generate(base, {}, [key], "/llama-cpp/models", None)
    err = capsys.readouterr().err

    assert "[org__" not in text  # section names use the short name
    assert "[my-model-Q4_K_M-3GB]" in text
    assert "model = /llama-cpp/models/org__my-model-GGUF/"
    "my-model-Q4_K_M-00001-of-00002.gguf" in text
    assert "mmproj = /llama-cpp/models/org__my-model-GGUF/mmproj-BF16.gguf" in text
    assert "ctx-size = 4096" in text
    assert "version = 1" in text
    assert err == ""  # no warnings expected


def test_generate_missing_dir_warns(tmp_path, monkeypatch, capsys):
    monkeypatch.setattr(gc, "ROOT", tmp_path)
    base = {"defaults": {}, "families": {}, "models": {"ghost": {}}}
    text = gc.generate(base, {}, ["ghost"], "/r", None)
    assert "not found on disk" in capsys.readouterr().err
    assert "version = 1" in text  # header still emitted


def test_generate_name_collision_numbered(tmp_path, monkeypatch):
    monkeypatch.setattr(gc, "ROOT", tmp_path)
    key = "m"
    d = tmp_path / "models" / key
    d.mkdir(parents=True)
    # Two groups that quantize to the same name and size
    (d / "a-Q4_K_M.gguf").write_bytes(b"\0" * 1024)
    (d / "b-Q4_K_M.gguf").write_bytes(b"\0" * 1024)
    base = {"defaults": {}, "families": {}, "models": {key: {}}}
    text = gc.generate(base, {}, [key], "/r", None)
    assert "[m-Q4_K_M-1GB]" in text
    assert "[m-Q4_K_M-1GB-2]" in text
    assert math.ceil(1024 / 1e9) == 1
