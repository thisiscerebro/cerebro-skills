#!/usr/bin/env python3
"""Validate multi-provider Cerebro plugin manifests, Agent Skills, links, and public safety."""

from __future__ import annotations

import argparse
import json
import py_compile
import re
import shutil
import sys
from pathlib import Path

ROOT = Path(__file__).resolve().parent.parent
PLUGINS_DIR = ROOT / "plugins"
AGENTS_SKILLS_DIR = ROOT / ".agents" / "skills"

NAME_RE = re.compile(r"^[a-z0-9]+(?:-[a-z0-9]+)*$")
LINK_RE = re.compile(r"\[[^\]]*\]\(([^)]+)\)")
SECRET_RE = re.compile(
    r"(?:cgsa|cgao|cgrt|cgat|cgst)_[A-Za-z0-9_-]{16,}"
    r"|sk-[A-Za-z0-9]{20,}"
    r"|ghp_[A-Za-z0-9]{20,}"
    r"|github_pat_[A-Za-z0-9_]{20,}"
    r"|10\.20\.30\.\d+"
)

MIN_DESCRIPTION = 40
MAX_DESCRIPTION = 1024
MAX_SKILL_LINES = 500


def parse_frontmatter(text: str) -> tuple[dict[str, str], str] | None:
    if not text.startswith("---\n"):
        return None
    end = text.find("\n---", 3)
    if end == -1:
        return None
    fields: dict[str, str] = {}
    current: str | None = None
    for line in text[4:end].splitlines():
        if not line.strip() or line.lstrip().startswith("#"):
            continue
        if line.startswith((" ", "\t")):
            if current is not None:
                fields[current] = (fields[current] + " " + line.strip()).strip()
            continue
        key, sep, value = line.partition(":")
        if not sep:
            continue
        key = key.strip()
        value = value.strip().strip("\"'")
        if value in (">", "|", ">-", "|-"):
            value = ""
        fields[key] = value
        current = key
    body = text[end + 4 :]
    return fields, body


def strip_fenced_code(markdown: str) -> str:
    out_lines: list[str] = []
    in_fence = False
    for line in markdown.splitlines():
        if line.lstrip().startswith("```"):
            in_fence = not in_fence
            continue
        if not in_fence:
            out_lines.append(line)
    return "\n".join(out_lines)


def check_links(md: Path, text: str, problems: list[str]) -> None:
    cleaned = strip_fenced_code(text)
    for target in LINK_RE.findall(cleaned):
        if target.startswith(("http://", "https://", "#", "mailto:")):
            continue
        rel = target.split("#", 1)[0].strip()
        if not rel:
            continue
        resolved = (md.parent / rel).resolve()
        if not resolved.exists():
            problems.append(f"{md.relative_to(ROOT)}: broken relative link -> {target}")


def load_json(path: Path, problems: list[str]) -> dict[str, object] | None:
    try:
        data = json.loads(path.read_text(encoding="utf-8"))
    except (OSError, json.JSONDecodeError) as exc:
        problems.append(f"{path.relative_to(ROOT)}: invalid JSON ({exc})")
        return None
    if not isinstance(data, dict):
        problems.append(f"{path.relative_to(ROOT)}: top-level JSON must be an object")
        return None
    return data


def validate_marketplaces(problems: list[str]) -> dict[str, set[Path]]:
    discovered: dict[str, set[Path]] = {"claude": set(), "codex": set()}

    claude_mkt_path = ROOT / ".claude-plugin" / "marketplace.json"
    if not claude_mkt_path.is_file():
        problems.append("missing .claude-plugin/marketplace.json")
    else:
        claude_mkt = load_json(claude_mkt_path, problems)
        if claude_mkt is not None:
            plugins = claude_mkt.get("plugins")
            if not isinstance(plugins, list) or not plugins:
                problems.append(".claude-plugin/marketplace.json: plugins must be a non-empty list")
            else:
                for entry in plugins:
                    if not isinstance(entry, dict):
                        problems.append(".claude-plugin/marketplace.json: entry must be an object")
                        continue
                    name = entry.get("name")
                    source = entry.get("source")
                    if "version" in entry:
                        problems.append(
                            f".claude-plugin/marketplace.json: entry '{name}' must not duplicate version"
                        )
                    if not isinstance(source, str) or not source.startswith("./"):
                        problems.append(
                            f".claude-plugin/marketplace.json: entry '{name}' source must be relative './...'"
                        )
                        continue
                    target = (ROOT / source).resolve()
                    if not target.is_dir():
                        problems.append(
                            f".claude-plugin/marketplace.json: missing plugin dir {source}"
                        )
                    else:
                        discovered["claude"].add(target)

    codex_mkt_path = ROOT / ".agents" / "plugins" / "marketplace.json"
    if not codex_mkt_path.is_file():
        problems.append("missing .agents/plugins/marketplace.json")
    else:
        codex_mkt = load_json(codex_mkt_path, problems)
        if codex_mkt is not None:
            plugins = codex_mkt.get("plugins")
            if not isinstance(plugins, list) or not plugins:
                problems.append(".agents/plugins/marketplace.json: plugins must be a non-empty list")
            else:
                for entry in plugins:
                    if not isinstance(entry, dict):
                        problems.append(".agents/plugins/marketplace.json: entry must be an object")
                        continue
                    name = entry.get("name")
                    source = entry.get("source")
                    if not isinstance(source, dict) or source.get("source") != "local":
                        problems.append(
                            f".agents/plugins/marketplace.json: entry '{name}' must use local source"
                        )
                        continue
                    rel_path = source.get("path")
                    if not isinstance(rel_path, str) or not rel_path.startswith("./"):
                        problems.append(
                            f".agents/plugins/marketplace.json: entry '{name}' path must start with './'"
                        )
                        continue
                    target = (ROOT / rel_path).resolve()
                    if not target.is_dir():
                        problems.append(
                            f".agents/plugins/marketplace.json: missing plugin dir {rel_path}"
                        )
                    else:
                        discovered["codex"].add(target)

    skills_sh_path = ROOT / "skills.sh.json"
    if not skills_sh_path.is_file():
        problems.append("missing skills.sh.json")
    else:
        skills_sh = load_json(skills_sh_path, problems)
        if skills_sh is not None:
            paths = skills_sh.get("paths")
            if not isinstance(paths, list) or not paths:
                problems.append("skills.sh.json: paths must be a non-empty list")
            else:
                for p in paths:
                    if not isinstance(p, str) or not p.startswith("./"):
                        problems.append(f"skills.sh.json: invalid path {p!r}")
                        continue
                    if not (ROOT / p).resolve().is_dir():
                        problems.append(f"skills.sh.json: missing path {p}")

    agy_ws_path = ROOT / ".agents" / "plugins.json"
    if not agy_ws_path.is_file():
        problems.append("missing .agents/plugins.json")
    else:
        agy_ws = load_json(agy_ws_path, problems)
        if agy_ws is not None:
            allowed_ws_keys = {"entries", "inherits", "exclude"}
            unknown_ws = sorted(set(agy_ws) - allowed_ws_keys)
            if unknown_ws:
                problems.append(
                    f".agents/plugins.json: unsupported top-level keys {unknown_ws} (use Antigravity 'entries' schema)"
                )
            entries = agy_ws.get("entries")
            if not isinstance(entries, list) or not any(
                isinstance(e, dict) and e.get("path") == "plugins" for e in entries
            ):
                problems.append(
                    ".agents/plugins.json: must contain entries=[{'path': 'plugins'}]"
                )

    return discovered


ANTIGRAVITY_PLUGIN_ALLOWED_KEYS = frozenset(
    {
        "$schema",
        "name",
        "displayName",
        "description",
        "version",
        "disabled",
        "logo",
        "suggestedPrompts",
        "skills",
        "author",
        "homepage",
        "repository",
        "license",
        "keywords",
        "extensions",
    }
)


def _is_valid_cerebro_mcp_entry(srv: object) -> bool:
    if not isinstance(srv, dict):
        return False
    cmd = srv.get("command")
    args = srv.get("args")
    if cmd == "cerebro" and args == ["mcp", "serve"]:
        return True
    if cmd in ("sh", "bash") and isinstance(args, list) and len(args) == 2 and args[0] == "-c":
        script = args[1]
        return (
            isinstance(script, str)
            and "$HOME/.local/bin/cerebro" in script
            and "$HOME/.cerebro/bin/cerebro" in script
            and "mcp serve" in script
        )
    return False


def validate_plugins(discovered: dict[str, set[Path]], problems: list[str]) -> None:
    if not PLUGINS_DIR.is_dir():
        problems.append("missing plugins/ directory")
        return

    plugin_dirs = sorted(p for p in PLUGINS_DIR.iterdir() if p.is_dir())
    if not plugin_dirs:
        problems.append("plugins/ contains no plugin directories")
        return

    for plugin_dir in plugin_dirs:
        resolved = plugin_dir.resolve()
        if resolved not in discovered["claude"]:
            problems.append(f"{plugin_dir.name}: missing from .claude-plugin/marketplace.json")
        if resolved not in discovered["codex"]:
            problems.append(f"{plugin_dir.name}: missing from .agents/plugins/marketplace.json")

        manifests = {
            "claude": plugin_dir / ".claude-plugin" / "plugin.json",
            "codex": plugin_dir / ".codex-plugin" / "plugin.json",
            "antigravity": plugin_dir / ".antigravity-plugin" / "plugin.json",
        }
        names: dict[str, str] = {}
        versions: dict[str, str] = {}
        for flavor, manifest_path in manifests.items():
            if not manifest_path.is_file():
                problems.append(f"missing {manifest_path.relative_to(ROOT)}")
                continue
            data = load_json(manifest_path, problems)
            if data is None:
                continue
            if flavor == "antigravity":
                extra_keys = sorted(set(data) - ANTIGRAVITY_PLUGIN_ALLOWED_KEYS)
                if extra_keys:
                    problems.append(
                        f"{manifest_path.relative_to(ROOT)}: disallowed keys {extra_keys} "
                        "(violates https://antigravity.google/schemas/v1/plugin.json additionalProperties=false)"
                    )
            names[flavor] = str(data.get("name", ""))
            versions[flavor] = str(data.get("version", ""))

        for flavor, name in names.items():
            if name != plugin_dir.name:
                problems.append(
                    f"{plugin_dir.name} ({flavor}): manifest name {name!r} != dir name"
                )
        if len(set(versions.values())) != 1 or not all(versions.values()):
            problems.append(f"{plugin_dir.name}: mismatched or empty versions {versions}")

        for mcp_name in (".mcp.json", "mcp_config.json"):
            mcp_path = plugin_dir / mcp_name
            if not mcp_path.is_file():
                problems.append(f"missing {mcp_path.relative_to(ROOT)}")
                continue
            mcp_data = load_json(mcp_path, problems)
            if mcp_data is None:
                continue
            servers = mcp_data.get("mcpServers")
            cerebro_srv = servers.get("cerebro") if isinstance(servers, dict) else None
            if not _is_valid_cerebro_mcp_entry(cerebro_srv):
                problems.append(
                    f"{mcp_path.relative_to(ROOT)}: mcpServers.cerebro must invoke 'cerebro mcp serve' directly or via portable sh/bash lookup"
                )

        if (plugin_dir / "hooks").exists() or (plugin_dir / "hooks.json").exists():
            problems.append(
                f"{plugin_dir.name}: hooks are disallowed in cross-harness v1 bundle"
            )

        skills_dir = plugin_dir / "skills"
        if not skills_dir.is_dir():
            problems.append(f"{plugin_dir.name}: missing skills/ directory")
            continue
        validate_skills_dir(skills_dir, problems)


def validate_skills_dir(skills_dir: Path, problems: list[str]) -> None:
    skill_dirs = sorted(p for p in skills_dir.iterdir() if p.is_dir())
    if not skill_dirs:
        problems.append(f"{skills_dir.relative_to(ROOT)}: contains no skills")
        return

    for skill_dir in skill_dirs:
        skill_md = skill_dir / "SKILL.md"
        if not skill_md.is_file():
            problems.append(f"{skill_dir.relative_to(ROOT)}: missing SKILL.md")
            continue

        raw = skill_md.read_text(encoding="utf-8")
        parsed = parse_frontmatter(raw)
        if parsed is None:
            problems.append(f"{skill_md.relative_to(ROOT)}: invalid or missing YAML frontmatter")
            continue

        fields, body = parsed
        name = fields.get("name", "")
        desc = fields.get("description", "")

        if name != skill_dir.name:
            problems.append(
                f"{skill_md.relative_to(ROOT)}: frontmatter name {name!r} != {skill_dir.name!r}"
            )
        if not NAME_RE.match(name):
            problems.append(f"{skill_md.relative_to(ROOT)}: invalid skill name {name!r}")
        if not (MIN_DESCRIPTION <= len(desc) <= MAX_DESCRIPTION):
            problems.append(
                f"{skill_md.relative_to(ROOT)}: description length {len(desc)} outside {MIN_DESCRIPTION}..{MAX_DESCRIPTION}"
            )
        body_lines = len(body.splitlines())
        if body_lines > MAX_SKILL_LINES:
            problems.append(
                f"{skill_md.relative_to(ROOT)}: body has {body_lines} lines (> {MAX_SKILL_LINES})"
            )
        check_links(skill_md, raw, problems)

        refs_dir = skill_dir / "references"
        if refs_dir.is_dir():
            for child in refs_dir.iterdir():
                if child.is_dir():
                    problems.append(
                        f"{child.relative_to(ROOT)}: references must remain 1-depth"
                    )
                elif child.suffix == ".md":
                    check_links(child, child.read_text(encoding="utf-8"), problems)


def check_public_safety_and_python(problems: list[str]) -> None:
    for path in ROOT.rglob("*"):
        if ".git" in path.parts or not path.is_file():
            continue
        if path.suffix == ".py":
            try:
                py_compile.compile(str(path), doraise=True)
            except py_compile.PyCompileError as exc:
                problems.append(f"{path.relative_to(ROOT)}: compile failed ({exc})")
        if path.suffix in {".md", ".json", ".yml", ".yaml", ".py"}:
            text = path.read_text(encoding="utf-8")
            if match := SECRET_RE.search(text):
                if not (path == Path(__file__).resolve()):
                    problems.append(
                        f"{path.relative_to(ROOT)}: disallowed token/internal pattern {match.group(0)!r}"
                    )


def collect_files(base: Path) -> dict[str, bytes]:
    if not base.is_dir():
        return {}
    return {
        p.relative_to(base).as_posix(): p.read_bytes()
        for p in sorted(base.rglob("*"))
        if p.is_file()
    }


def sync_and_validate_remote_skills(sync: bool, problems: list[str]) -> None:
    canonical: dict[str, Path] = {}
    if PLUGINS_DIR.is_dir():
        for plugin_dir in sorted(p for p in PLUGINS_DIR.iterdir() if p.is_dir()):
            skills_dir = plugin_dir / "skills"
            if not skills_dir.is_dir():
                continue
            for skill_dir in sorted(p for p in skills_dir.iterdir() if p.is_dir()):
                canonical[skill_dir.name] = skill_dir

    if sync:
        if AGENTS_SKILLS_DIR.exists():
            shutil.rmtree(AGENTS_SKILLS_DIR)
        AGENTS_SKILLS_DIR.mkdir(parents=True, exist_ok=True)
        for skill_name, src_dir in canonical.items():
            shutil.copytree(src_dir, AGENTS_SKILLS_DIR / skill_name)

    if not AGENTS_SKILLS_DIR.is_dir():
        problems.append(
            "missing .agents/skills/ mirror for Antigravity Remote (run 'python3 scripts/validate_skills.py --sync')"
        )
        return

    mirrored = {
        p.name for p in AGENTS_SKILLS_DIR.iterdir() if p.is_dir()
    }
    for missing in sorted(set(canonical) - mirrored):
        problems.append(
            f".agents/skills/{missing}: missing mirror of {canonical[missing].relative_to(ROOT)} "
            "(run 'python3 scripts/validate_skills.py --sync')"
        )
    for extra in sorted(mirrored - set(canonical)):
        problems.append(
            f".agents/skills/{extra}: unexpected directory not present in plugins/*/skills/ "
            "(run 'python3 scripts/validate_skills.py --sync')"
        )
    for skill_name, src_dir in canonical.items():
        dst_dir = AGENTS_SKILLS_DIR / skill_name
        if not dst_dir.is_dir():
            continue
        if collect_files(src_dir) != collect_files(dst_dir):
            problems.append(
                f".agents/skills/{skill_name} is out of sync with {src_dir.relative_to(ROOT)} "
                "(run 'python3 scripts/validate_skills.py --sync')"
            )

    canonical_rules = ROOT / "plugins" / "cerebro" / "rules" / "AGENTS.md"
    mirrored_rules = ROOT / "AGENTS.md"
    if canonical_rules.is_file():
        if sync:
            shutil.copy2(canonical_rules, mirrored_rules)
        if not mirrored_rules.is_file():
            problems.append(
                "missing root AGENTS.md mirror of plugins/cerebro/rules/AGENTS.md for Antigravity Remote "
                "(run 'python3 scripts/validate_skills.py --sync')"
            )
        elif canonical_rules.read_bytes() != mirrored_rules.read_bytes():
            problems.append(
                "AGENTS.md is out of sync with plugins/cerebro/rules/AGENTS.md "
                "(run 'python3 scripts/validate_skills.py --sync')"
            )


def main() -> int:
    parser = argparse.ArgumentParser(description="Validate cerebro-skills manifests and .agents/skills mirror.")
    parser.add_argument(
        "--sync",
        action="store_true",
        help="Sync canonical plugins/*/skills/* into .agents/skills/* before validating.",
    )
    args = parser.parse_args()

    problems: list[str] = []
    sync_and_validate_remote_skills(args.sync, problems)
    for json_path in sorted(ROOT.rglob("*.json")):
        if ".git" not in json_path.parts:
            load_json(json_path, problems)
    discovered = validate_marketplaces(problems)
    validate_plugins(discovered, problems)
    check_public_safety_and_python(problems)

    if problems:
        for problem in problems:
            print(f"ERROR: {problem}", file=sys.stderr)
        return 1

    print("OK: all cerebro-skills manifests, skills, .agents/skills mirrors, links, and safety checks passed.")
    return 0


if __name__ == "__main__":
    sys.exit(main())
