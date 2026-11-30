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


async def test_child_ctx(h, ctx):
    dispose_alpha = await ctx.mount(alpha_plugin)
    await ctx.mount(beta_plugin)
    await dispose_alpha()
    assert "alpha" not in h.tools
    assert "beta" in h.tools


async def test_parent_sees_child(h, ctx):
    await ctx.mount(alpha_plugin)
    await ctx.mount(beta_plugin)
    await ctx.revert_all()
    assert "alpha" not in h.tools
    assert "beta" not in h.tools


async def test_dispose_then_revert_all_is_safe(h, ctx):
    dispose = await ctx.mount(greet_plugin)
    await dispose()
    await ctx.revert_all()
    assert "greet" not in h.tools
