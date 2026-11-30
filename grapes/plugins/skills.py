from __future__ import annotations

from dataclasses import dataclass
from pathlib import Path
from typing import TYPE_CHECKING

if TYPE_CHECKING:
    from grapes.context import Context, Plugin


@dataclass(frozen=True)
class Skill:
    name: str
    description: str
    path: Path


def parse_frontmatter(text: str) -> dict[str, str]:
    lines = text.splitlines()
    if not lines or lines[0].strip() != "---":
        return {}
    fields: dict[str, str] = {}
    i = 1
    while i < len(lines):
        line = lines[i]
        if line.strip() == "---":
            break
        if ":" in line:
            key, value = line.split(":", 1)
            value = value.strip()
            if len(value) > 1 and value[0] == value[-1] and value[0] in "\"'":
                value = value[1:-1]
            if value in (">", "|"):
                folded: list[str] = []
                i += 1
                while i < len(lines) and lines[i][:1] in (" ", "\t"):
                    folded.append(lines[i].strip())
                    i += 1
                fields[key.strip()] = " ".join(part for part in folded if part)
                continue
            fields[key.strip()] = value
        i += 1
    return fields


def scan_skills(dirs: list[Path]) -> list[Skill]:
    found: dict[str, Skill] = {}
    for d in dirs:
        if not d.is_dir():
            continue
        for skill_dir in sorted(d.iterdir()):
            maker = skill_dir / "SKILL.md"
            if not maker.is_file():
                continue
            fields = parse_frontmatter(maker.read_text(encoding="utf-8"))
            name = fields.get("name") or skill_dir.name
            if name not in found:
                found[name] = Skill(name, fields.get("description", ""), maker)
    return list(found.values())


def _similar(names: list[str], name: str) -> list[str]:
    base = name.lower()
    return [n for n in names if base in n.lower() or n.lower() in base][:3]


def _body(text: str) -> str:
    lines = text.splitlines()
    if not lines or lines[0].strip() != "---":
        return text.strip()
    for i, line in enumerate(lines):
        if i and line.strip() == "---":
            return "\n".join(lines[i + 1 :]).strip()
    return text.strip()


def read_skill(dirs: list[Path], name: str) -> str:
    skills = scan_skills(dirs)
    for s in skills:
        if s.name == name:
            return _body(s.path.read_text(encoding="utf-8"))
    similar = _similar([s.name for s in skills], name)
    if similar:
        return f"No skill named {name} \n\nDid you mean one of these?\n" + "\n".join(
            similar
        )
    return f"No skill named {name}"


SKILL_SCHEMA = {
    "type": "object",
    "properties": {
        "name": {"type": "string", "description": "Name of the skill to load"}
    },
    "required": ["name"],
}


def skill_plugin(dirs: list[Path]) -> Plugin:
    def plugin(ctx: Context) -> None:
        def skill_tool(name: str) -> str:
            return read_skill(dirs, name)

        ctx.register_tool(
            "skill",
            skill_tool,
            description="load a skill's full instructions by name, as listed in the catalog",
            parameters=SKILL_SCHEMA,
        )

    return plugin


def session_prompt(root: Path, dirs: list[Path]) -> str:
    parts: list[str] = []
    agents = root / "AGENTS.md"
    if agents.is_file():
        parts.append(agents.read_text(encoding="utf-8"))
    skills = scan_skills(dirs)
    if skills:
        catalog = "\n".join(f"- {s.name}: {s.description}" for s in skills)
        parts.append(
            "## Skills\n\n"
            + catalog
            + "\n\nLoad a skill's full instructions with the `skill` tool "
            "when a task matches its description."
        )
    return "\n\n".join(parts)
