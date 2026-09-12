#!/usr/bin/env python3
"""Generate llama-server-config.ini from the toml config + a model dir scan.

Usage:
    generate-config [machine] [--model KEY] [--family FAM]
                   [--root /llama-cpp/models] [--out PATH]

Config sources (merged in order):
    defaults.toml        [defaults] + [families.*] + [models."<dir>"]
                         catalog (shared, no file names)
    machines/<name>.toml machine [defaults], optional `include` selection,
                         and per-model [models."<dir>"] overrides/excludes

Reads the toml files, scans the model directories for *.gguf files,
groups shards, resolves per-file settings (defaults -> machine defaults
-> family -> catalog model -> machine model -> first matching override)
and writes the ini atomically. Stdlib only.

Filters:
    --model KEY   serve only that model dir key (wins over --family)
    --family FAM  serve only models whose family is FAM
    (no filter    serve every model selected by the machine's `include`
                  list, or every model in defaults.toml if absent)

Legacy top-level layout fallback (pre-migration): the scanner also
accepts model dirs at the repo top level; models/ is preferred.
"""

import argparse
import fnmatch
import math
import os
import re
import sys
import tomllib
from pathlib import Path

# Repo root: two levels up from src/llama_models/
ROOT = Path(__file__).resolve().parents[2]

# Trailing shard marker in a gguf basename: -00001-of-00003
SHARD_RE = re.compile(r"^(?P<base>.+)-(?P<idx>\d{5})-of-(?P<total>\d{5})$")
# Quant tag, searched in the first shard's basename
QUANT_RE = re.compile(
    r"(UD-)?(IQ\d+[A-Z0-9_]*|Q\d+K?[A-Z0-9_]*|BF16|F16|F32|MXFP4[A-Z0-9_]*)"
)
# Basename prefixes that never become server sections
SKIP_PREFIXES = ("mmproj", "mtp-", "imatrix", "dflash")
# toml keys that are metadata, not ini settings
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


def group_shards(dirpath: Path, model: dict,
                 extra_exclude: list[str] | None = None) -> list[dict]:
    """Scan the dir and group shard files. Returns sorted group dicts:
    {"relpath": first-shard relpath, "shards": [relpaths], "complete": bool}
    """
    exclude = list(model.get("exclude", [])) + list(extra_exclude or [])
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


def resolve_settings(base: dict, machine: dict, key: str,
                     model: dict, group_relpath: str) -> dict:
    """Merge defaults -> machine defaults -> family -> catalog model ->
    machine model -> first matching override (catalog, then machine).
    `base` is the defaults.toml dict (defaults + families + catalog)."""
    settings: dict[str, str] = dict(base.get("defaults", {}))
    settings.update(machine.get("defaults", {}))
    family = model.get("family")
    if family:
        families = base.get("families", {})
        if family not in families:
            warn(f"model uses unknown family {family!r}")
        else:
            settings.update(families[family])
    for k, v in model.items():
        if k not in META_KEYS:
            settings[k] = v
    mmodel = machine.get("models", {}).get(key, {})
    for k, v in mmodel.items():
        if k not in META_KEYS:
            settings[k] = v
    for ov in list(model.get("overrides", [])) + list(mmodel.get("overrides", [])):
        if fnmatch.fnmatch(group_relpath, ov.get("match", "\x00")):
            for k, v in ov.items():
                if k != "match":
                    settings[k] = v
            break
    return settings


def select_models(base: dict, machine: dict,
                  model_key: str | None, family: str | None) -> list[str]:
    """Return the ordered list of model dir keys to generate."""
    models = base["models"]
    keys = [k for k in models if models[k].get("serve") is not False]

    include = machine.get("include")
    if include:
        unknown = [k for k in include if k not in models]
        for k in unknown:
            warn(f"machine include lists unknown model: {k!r}")
        wanted = set(include)
        keys = [k for k in keys if k in wanted]

    if model_key:
        if model_key not in models:
            sys.exit(f"error: unknown model dir key: {model_key!r} "
                     f"(known: {', '.join(models)})")
        return [model_key]  # --model wins over --family and include
    if family:
        keys = [k for k in keys if models[k].get("family") == family]
    return keys


def warn_orphan_dirs(base: dict) -> None:
    """Warn about dirs on disk that are not in defaults.toml."""
    models = base["models"]

    models_dir = ROOT / "models"
    if models_dir.is_dir():
        for d in sorted(models_dir.iterdir()):
            if d.is_dir() and d.name not in models:
                warn(f"dir on disk not in defaults.toml: models/{d.name}")

    for d in sorted(ROOT.iterdir()):
        if not d.is_dir() or d.name.startswith("."):
            continue
        if d.name in ("machines", "scripts", "__pycache__", "models") \
                or d.name in models:
            continue
        try:
            has_gguf = any(p.suffix == ".gguf" for p in d.iterdir())
        except OSError:
            continue
        if has_gguf:
            warn(f"dir on disk not in defaults.toml: {d.name}")


def generate(base: dict, machine: dict, keys: list[str],
             root: str, machine_name: str | None) -> str:
    lines = [
        "; Generated by generate-config from defaults.toml"
        + (f" + machines/{machine_name}" if machine_name else "")
        + " — do not edit by hand.",
        "",
        "version = 1",
    ]
    used_names: dict[str, int] = {}

    for key in keys:
        model = base["models"][key]
        dirpath = find_model_dir(key)
        if dirpath is None:
            warn(f"model dir in defaults.toml not found on disk: {key}")
            continue

        dir_display = f"{root}/{key}"
        mmodel = machine.get("models", {}).get(key, {})
        groups = group_shards(dirpath, model, mmodel.get("exclude", []))
        if not groups:
            warn(f"no serveable gguf files found in {key}")
            continue

        mmproj = find_mmproj(dirpath)
        short = short_name(key)
        draft_warned = False

        for g in groups:
            settings = resolve_settings(base, machine, key, model, g["relpath"])
            if not g["complete"]:
                continue
            draft = settings.get("model-draft")
            if draft and not draft.startswith("/"):
                if not draft_warned and not (dirpath / draft).is_file():
                    warn(f"{key}: model-draft file not found on disk: "
                         f"{draft} (run scripts/{key}.sh to download it)")
                draft_warned = True
                settings["model-draft"] = f"{dir_display}/{draft}"
            try:
                size_bytes = sum((dirpath / s).stat().st_size
                                 for s in g["shards"])
            except OSError as e:
                warn(f"{key}: cannot stat shard for {g['relpath']}: {e}; "
                     f"skipping group")
                continue
            size_gb = math.ceil(size_bytes / 1e9)
            name = f"{short}-{quant_of(Path(g['relpath']).name)}-{size_gb}GB"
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


def load_toml(path: Path, what: str) -> dict:
    if not path.is_file():
        sys.exit(f"error: {what} not found: {path}")
    with open(path, "rb") as f:
        return tomllib.load(f)


def main() -> None:
    ap = argparse.ArgumentParser(description=__doc__.splitlines()[0])
    ap.add_argument("machine", nargs="?",
                    help="machine name; loads machines/<name>.toml "
                         "(default: no machine overrides)")
    ap.add_argument("--model", metavar="KEY",
                    help="serve only this model dir key (wins over --family)")
    ap.add_argument("--family", metavar="FAM",
                    help="serve only models of this family")
    ap.add_argument("--defaults", default=str(ROOT / "defaults.toml"),
                    help="shared defaults/families/catalog file "
                         "(default: %(default)s)")
    ap.add_argument("--machines-dir", default=str(ROOT / "machines"),
                    help="dir holding machine toml files (default: %(default)s)")
    ap.add_argument("--root", default="/llama-cpp/models",
                    help="container-style path prefix for all ini paths "
                         "(default: %(default)s)")
    ap.add_argument("--out", default=str(ROOT / "llama-server-config.ini"),
                    help="output path (default: %(default)s)")
    args = ap.parse_args()

    base = load_toml(Path(args.defaults), "defaults file")
    if "models" not in base:
        sys.exit(f"error: no [models.*] catalog in {args.defaults}")
    machine: dict = {}
    if args.machine:
        mpath = Path(args.machines_dir) / f"{args.machine}.toml"
        if not mpath.is_file():
            available = sorted(p.stem for p in
                               Path(args.machines_dir).glob("*.toml")) \
                if Path(args.machines_dir).is_dir() else []
            sys.exit(f"error: no machine file: {mpath}"
                     + (f"\navailable machines: {', '.join(available)}"
                        if available else ""))
        machine = load_toml(mpath, "machine file")

    keys = select_models(base, machine, args.model, args.family)
    if not keys:
        sys.exit("error: no models selected — nothing to generate")

    warn_orphan_dirs(base)
    text = generate(base, machine, keys, args.root, args.machine)

    out = Path(args.out)
    out.parent.mkdir(parents=True, exist_ok=True)
    tmp = out.with_name(out.name + ".tmp")
    tmp.write_text(text)
    os.replace(tmp, out)
    print(f"wrote {out} ({len(keys)} model dir"
          f"{'s' if len(keys) != 1 else ''})")


if __name__ == "__main__":
    main()
