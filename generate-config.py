#!/usr/bin/env python3
"""Generate llama-server-config.ini from models.toml + a scan of the model dirs.

Usage:
    python3 generate-config.py [--toml PATH] [--root /llama-cpp/models] [--out PATH]

Reads models.toml (single source of truth), scans the model directories
for *.gguf files, groups shards, resolves per-file settings
(defaults -> family -> directory -> first matching override) and writes
the ini atomically. Stdlib only. See PLAN.md section 5.

During the migration window the model dirs may still live at the top
level instead of under models/; both layouts map to the same container
paths, so the scanner accepts either (models/ preferred).
"""

import argparse
import fnmatch
import os
import re
import sys
import tomllib
from pathlib import Path

ROOT = Path(__file__).resolve().parent

# Trailing shard marker in a gguf basename: -00001-of-00003
SHARD_RE = re.compile(r"^(?P<base>.+)-(?P<idx>\d{5})-of-(?P<total>\d{5})$")
# Quant tag, searched in the first shard's basename
QUANT_RE = re.compile(
    r"(UD-)?(IQ\d+[A-Z0-9_]*|Q\d+K?[A-Z0-9_]*|BF16|F16|F32|MXFP4[A-Z0-9_]*)"
)
# Basename prefixes that never become server sections
SKIP_PREFIXES = ("mmproj", "mtp-", "imatrix", "dflash")
# models.toml keys that are metadata, not ini settings
META_KEYS = {"repo", "family", "serve", "files", "exclude", "overrides"}


def warn(msg: str) -> None:
    print(f"warning: {msg}", file=sys.stderr)


def iter_gguf(dirpath: Path):
    """Yield *.gguf under dirpath (sorted, .cache/ skipped)."""
    for p in sorted(dirpath.rglob("*.gguf")):
        if ".cache" in p.parts:
            continue
        yield p


def find_model_dir(key: str) -> Path | None:
    """Locate the on-disk dir for a toml key (models/ preferred)."""
    for cand in (ROOT / "models" / key, ROOT / key):
        if cand.is_dir():
            return cand
    return None


def short_name(key: str) -> str:
    """Dir key minus its <org>__ prefix and a trailing -GGUF."""
    name = key.split("__", 1)[1] if "__" in key else key
    if name.endswith("-GGUF"):
        name = name[: -len("-GGUF")]
    return name


def quant_of(basename: str) -> str:
    m = QUANT_RE.search(basename)
    if m:
        return m.group(0)
    # Fallback: sanitized full basename
    return re.sub(r"[^A-Za-z0-9._-]", "-", basename.removesuffix(".gguf"))


def find_mmproj(dirpath: Path) -> Path | None:
    """Prefer a mmproj whose name contains BF16, else the first found."""
    cands = sorted(p for p in dirpath.rglob("mmproj*.gguf") if ".cache" not in p.parts)
    if not cands:
        return None
    for p in cands:
        if "BF16" in p.name:
            return p
    return cands[0]


def group_shards(dirpath: Path, model: dict) -> list[dict]:
    """Scan the dir and group shard files. Returns sorted group dicts:
    {"relpath": first-shard relpath, "shards": [relpaths], "complete": bool}
    """
    exclude = model.get("exclude", [])
    groups: dict[str, list[tuple[int, int, str]]] = {}
    for p in iter_gguf(dirpath):
        rel = p.relative_to(dirpath).as_posix()
        base = p.name
        if base.startswith(SKIP_PREFIXES):
            continue
        if any(fnmatch.fnmatch(rel, g) for g in exclude):
            continue
        stem = base.removesuffix(".gguf")
        m = SHARD_RE.match(stem)
        if m:
            gkey = rel[: -len(base)] + m.group("base") + ".gguf"
            groups.setdefault(gkey, []).append(
                (int(m.group("idx")), int(m.group("total")), rel)
            )
        else:
            groups.setdefault(rel, []).append((0, 0, rel))

    out = []
    for gkey, shards in groups.items():
        shards.sort()
        first = shards[0][2]
        if shards[0][0] > 0:
            total = shards[0][1]
            have = {idx for idx, _, _ in shards}
            complete = have == set(range(1, total + 1))
            if not complete:
                missing = sorted(set(range(1, total + 1)) - have)
                warn(f"incomplete shard group {gkey}: missing {missing}")
        else:
            complete = True
        out.append({"relpath": first, "shards": [s[2] for s in shards],
                    "complete": complete})
    out.sort(key=lambda g: g["relpath"])
    return out


def resolve_settings(data: dict, model: dict, group_relpath: str) -> dict:
    """Merge defaults -> family -> dir keys -> first matching override."""
    settings: dict[str, str] = dict(data.get("defaults", {}))
    family = model.get("family")
    if family:
        families = data.get("families", {})
        if family not in families:
            warn(f"model uses unknown family {family!r}")
        else:
            settings.update(families[family])
    for k, v in model.items():
        if k not in META_KEYS:
            settings[k] = v
    for ov in model.get("overrides", []):
        if fnmatch.fnmatch(group_relpath, ov.get("match", "\x00")):
            for k, v in ov.items():
                if k != "match":
                    settings[k] = v
            break
    return settings


def warn_orphan_dirs(data: dict) -> None:
    """Warn about dirs on disk that are not in models.toml."""
    ignored = set(data.get("ignored-dirs", []))
    models = data["models"]
    seen = set()

    models_dir = ROOT / "models"
    if models_dir.is_dir():
        for d in sorted(models_dir.iterdir()):
            if d.is_dir():
                seen.add(d.name)
                if d.name not in models and d.name not in ignored:
                    warn(f"dir on disk not in models.toml: models/{d.name}")

    for d in sorted(ROOT.iterdir()):
        if not d.is_dir() or d.name in (".git", "models", "scripts",
                                       "__pycache__", "_legacy"):
            continue
        if d.name in ignored:
            continue
        if any(iter_gguf(d)):
            seen.add(d.name)
            if d.name not in models:
                warn(f"dir on disk not in models.toml: {d.name}")


def generate(data: dict, root: str) -> str:
    lines = [
        "; Generated by generate-config.py from models.toml — do not edit by hand.",
        "",
        "version = 1",
    ]
    used_names: dict[str, int] = {}

    for key, model in data["models"].items():
        if model.get("serve") is False:
            continue
        dirpath = find_model_dir(key)
        if dirpath is None:
            warn(f"model dir in models.toml not found on disk: {key}")
            continue

        dir_display = f"{root}/{key}"
        groups = group_shards(dirpath, model)
        if not groups:
            warn(f"no serveable gguf files found in {key}")
            continue

        mmproj = find_mmproj(dirpath)
        short = short_name(key)

        for g in groups:
            settings = resolve_settings(data, model, g["relpath"])
            name = f"{short}-{quant_of(Path(g['relpath']).name)}"
            n = used_names.get(name, 0) + 1
            used_names[name] = n
            if n > 1:
                name = f"{name}-{n}"

            lines.append("")
            lines.append(f"[{name}]")
            lines.append(f"model = {dir_display}/{g['relpath']}")
            if mmproj is not None:
                lines.append(
                    f"mmproj = {dir_display}/{mmproj.relative_to(dirpath).as_posix()}"
                )
            for k, v in settings.items():
                lines.append(f"{k} = {v}")

    return "\n".join(lines) + "\n"


def main() -> None:
    ap = argparse.ArgumentParser(description=__doc__.splitlines()[0])
    ap.add_argument("--toml", default=str(ROOT / "models.toml"),
                    help="path to models.toml (default: %(default)s)")
    ap.add_argument("--root", default="/llama-cpp/models",
                    help="container-style path prefix for all ini paths "
                         "(default: %(default)s)")
    ap.add_argument("--out", default=str(ROOT / "llama-server-config.ini"),
                    help="output path (default: %(default)s)")
    args = ap.parse_args()

    with open(args.toml, "rb") as f:
        data = tomllib.load(f)

    warn_orphan_dirs(data)
    text = generate(data, args.root)

    out = Path(args.out)
    tmp = out.with_name(out.name + ".tmp")
    tmp.write_text(text)
    os.replace(tmp, out)
    print(f"wrote {out}")


if __name__ == "__main__":
    main()
