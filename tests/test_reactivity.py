from __future__ import annotations

from typing import TYPE_CHECKING

if TYPE_CHECKING:
    from grapes.context import Context


def alpha_plugin(ctx: Context) -> None:
    ctx.register_tool(
        "alpha",
        lambda: "a",
        description="alpha",
        parameters={"type": "object", "properties": {}},
    )


def beta_plugin(ctx: Context) -> None:
    ctx.register_tool(
        "beta",
        lambda: "b",
        description="beta",
        parameters={"type": "object", "properties": {}},
    )


def greet_plugin(ctx: Context) -> None:
    ctx.register_tool(
        "greet",
        lambda: "hello",
        description="greet",
        parameters={"type": "object", "properties": {}},
    )


async def test_two_contexts(h):
    ctx_a = h.create_context()
    alpha_plugin(ctx_a)
    ctx_b = h.create_context()
    beta_plugin(ctx_b)
    await ctx_a.revert_all()

    assert "alpha" not in h.tools
    assert "beta" in h.tools


async def test_plugin_dependency_missing(h, ctx):
    await ctx.mount(greet_plugin, inject=["language"])
    assert "greet" not in h.tools


async def test_plugin_dependency_present(h, ctx):
    ctx.provide("language", "en")
    await ctx.mount(greet_plugin, inject=["language"])
    assert "greet" in h.tools


async def test_dependency_satisfied_by_falsy_value(h, ctx):
    ctx.provide("language", "")
    await ctx.mount(greet_plugin, inject=["language"])
    assert "greet" in h.tools


async def test_activate_automatically(h, ctx):
    await ctx.mount(greet_plugin, inject=["language"])
    assert "greet" not in h.tools

    ctx.provide("language", "en")
    await h.wait_until_idle()
    assert "greet" in h.tools


async def test_deactivation_when_value_removed(h, ctx):
    await ctx.mount(greet_plugin, inject=["language"])

    remove = ctx.provide("language", "en")
    await h.wait_until_idle()
    assert "greet" in h.tools

    await remove()
    await h.wait_until_idle()
    assert "greet" not in h.tools
