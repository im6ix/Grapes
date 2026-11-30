from pathlib import Path

from grapes.plugins.skills import (
    Skill,
    scan_skills,
    session_prompt,
    skill_plugin,
)


def make_skill(
    root: Path, folder: str, frontmatter: str, body: str = "instructions\n"
) -> Path:
    skill_dir = root / folder
    skill_dir.mkdir(parents=True)
    marker = skill_dir / "SKILL.md"
    marker.write_text(f"---\n{frontmatter}\n---\n\n{body}", encoding="utf-8")
    return marker


def test_scan_finds_a_skill(tmp_path):
    marker = make_skill(tmp_path, "demo", "name: demo\ndescription: a demo skill")

    skills = scan_skills([tmp_path])

    assert skills == [Skill(name="demo", description="a demo skill", path=marker)]


def test_scan_parses_folded_descriptions(tmp_path):
    make_skill(
        tmp_path,
        "caveman",
        "name: caveman\ndescription: >\n  cuts output tokens\n  keeps accuracy",
    )

    skills = scan_skills([tmp_path])

    assert skills[0].description == "cuts output tokens keeps accuracy"


def test_scan_strips_quoted_descriptions(tmp_path):
    make_skill(tmp_path, "demo", 'name: demo\ndescription: "must use this first"')

    skills = scan_skills([tmp_path])

    assert skills[0].description == "must use this first"


def test_project_dir_shadows_the_same_name(tmp_path):
    project = tmp_path / "project"
    user = tmp_path / "user"
    project.mkdir()
    user.mkdir()
    make_skill(project, "commit", "name: commit\ndescription: the project one")
    make_skill(user, "commit", "name: commit\ndescription: the user one")

    skills = scan_skills([project, user])

    assert [s.description for s in skills] == ["the project one"]


def test_scan_skips_missing_dirs(tmp_path):
    make_skill(tmp_path, "demo", "name: demo\ndescription: a demo skill")

    skills = scan_skills([tmp_path / "nope", tmp_path])

    assert [s.name for s in skills] == ["demo"]


async def test_read_skill_returns_the_body(ctx, tmp_path):
    make_skill(
        tmp_path,
        "demo",
        "name: demo\ndescription: a demo skill",
        body="the instructions\n",
    )
    await ctx.mount(skill_plugin([tmp_path]))

    result = await ctx.call_tool("skill", name="demo")

    assert result == "the instructions"


async def test_read_skill_suggests_close_names(ctx, tmp_path):
    make_skill(tmp_path, "ponytail", "name: ponytail\ndescription: be lazy")
    await ctx.mount(skill_plugin([tmp_path]))

    result = await ctx.call_tool("skill", name="pony")

    assert result.startswith("No skill named pony")
    assert "ponytail" in result


def test_session_prompt_joins_agents_md_and_the_catalog(tmp_path):
    (tmp_path / "AGENTS.md").write_text(
        "# Project notes\n\nbe careful\n", encoding="utf-8"
    )
    skills_dir = tmp_path / ".agents/skills"
    make_skill(skills_dir, "demo", "name: demo\ndescription: a demo skill")

    prompt = session_prompt(tmp_path, [skills_dir])

    assert "# Project notes" in prompt
    assert "- demo: a demo skill" in prompt
    assert "`skill` tool" in prompt


def test_session_prompt_is_empty_without_sources(tmp_path):
    assert session_prompt(tmp_path, [tmp_path / ".agents/skills"]) == ""
