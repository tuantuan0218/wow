from __future__ import annotations

import re
from pathlib import Path

import pytest
from luaparser import ast


ROOT = Path(__file__).resolve().parents[1]
LUA = ROOT / "game_addons" / "PBRotate" / "PBRotate.lua"
PY = ROOT / "press_macro.py"
TOC = ROOT / "game_addons" / "PBRotate" / "PBRotate.toc"


@pytest.fixture(scope="module")
def lua_source() -> str:
    return LUA.read_text(encoding="utf-8")


@pytest.fixture(scope="module")
def py_source() -> str:
    return PY.read_text(encoding="utf-8")


def test_lua_syntax() -> None:
    ast.parse(LUA.read_text(encoding="utf-8"))


def test_macro_is_declared_and_generated(lua_source: str) -> None:
    assert 'local MACRO_NAME = "PBRNEXT"' in lua_source
    assert 'local MACRO_BODY = "/run CastSpellByID(PBRNextSpellID)"' in lua_source
    assert re.search(r"local function\s+ensureMacro\s*\(", lua_source)
    assert re.search(r"pcall\s*\(\s*EditMacro\s*,", lua_source)
    assert re.search(r"pcall\s*\(\s*CreateMacro\s*,", lua_source)
    assert re.search(r"ensureMacro\s*\(\s*\)", lua_source)


def test_macro_uses_live_decision_export(lua_source: str) -> None:
    assert "_G.PBRNextSpellID = sp and sp.ids[1] or 0" in lua_source
    assert "_G.PBRNextSpellID = 0" in lua_source
    assert "CastSpellByID(PBRNextSpellID)" in lua_source
    assert "CastSpellByName" not in lua_source


def test_lua_main_loop_is_enabled(lua_source: str) -> None:
    assert re.search(r"local\s+ENABLED\s*=\s*true\b", lua_source)
    assert re.search(r"C_Timer\.NewTicker\s*\(", lua_source)


def test_addon_is_enabled() -> None:
    assert TOC.is_file()
    assert not (TOC.parent / "PBRotate.toc.disabled").exists()
    assert "PBRotate.lua" in TOC.read_text(encoding="utf-8")


def test_press_macro_guard_and_key_map(py_source: str) -> None:
    assert "foreground_is_wow" in py_source
    assert "MapVirtualKeyW" in py_source
    assert "KEYEVENTF_KEYUP" in py_source
    for key in "0123456789abcdefghijklmnopqrstuvwxyz":
        assert re.search(rf'"{key}":\s*0x[0-9A-Fa-f]+', py_source)


def test_no_combat_macro_edit_violation(lua_source: str) -> None:
    ensure = re.search(r"local function ensureMacro\(\).*?(?=\n-- ═)", lua_source, re.S)
    assert ensure
    assert "InCombatLockdown()" in ensure.group(0)
