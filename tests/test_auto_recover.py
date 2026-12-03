"""auto_recover 纯逻辑单测（2026-12-04 补：本模块曾实测出 bug 却零测试覆盖）。

两个历史事故的回归锚：
  1. import 即启动 watchdog 主循环（模块顶层 while True）——「import 做活体测试」
     直接变成第二个 watchdog，每 30s rm+重挂泄漏 code page。
     修复后 import 必须零副作用（本文件能 import 通过即回归通过）。
  2. 过期 state 盲区：state 存在但 pid/L 已换代 → watchdog 永远静默。
     tap_state_ok 的 pid/L 校验就是防这个；patched 检查是废案
     （call finally 还原 c.f 是正常终态，勿复活）。
"""
from __future__ import annotations

import json
import sys
import time
from pathlib import Path

import pytest

ROOT = Path(__file__).resolve().parents[1]
sys.path.insert(0, str(ROOT / "tools"))

import auto_recover as ar  # noqa: E402  ← import 即测试：顶层循环已入 main()


@pytest.fixture
def state_file(tmp_path, monkeypatch):
    """把 ar.STATE 指到临时文件，避免碰产线 state。"""
    p = tmp_path / 'flash_tap_state.json'
    monkeypatch.setattr(ar, 'STATE', str(p))
    return p


def _write_state(p, **kw):
    st = {'pid': 23088, 'L': 0x26135762108, 'verified_at': time.time()}
    st.update(kw)
    p.write_text(json.dumps(st), encoding='utf-8')
    return st


# ══ tap_state_ok：pid / L 匹配性（只读校验）════════════════════════

def test_state_ok_when_pid_and_l_match(state_file):
    _write_state(state_file)
    ok, why = ar.tap_state_ok(23088, 0x26135762108, {})
    assert ok is True
    assert why == 'ok'


def test_state_stale_on_pid_mismatch(state_file):
    """跨 boot（含 pid 复用）→ 过期。本日实测踩中的场景。"""
    _write_state(state_file, pid=9999)
    ok, why = ar.tap_state_ok(23088, 0x26135762108, {})
    assert ok is False
    assert 'pid' in why


def test_state_stale_on_l_mismatch(state_file):
    """重登/换角色换 L → 过期。"""
    _write_state(state_file, L=0xDEAD)
    ok, why = ar.tap_state_ok(23088, 0x26135762108, {})
    assert ok is False
    assert 'L' in why


def test_state_unreadable_is_stale(state_file):
    state_file.write_text('not json{', encoding='utf-8')
    ok, why = ar.tap_state_ok(23088, 0x26135762108, {})
    assert ok is False
    assert '不可读' in why


def test_state_ok_tolerates_missing_l_fields(state_file):
    """L 缺字段不误判（fresh_L 为 None 时跳过 L 比对）。"""
    _write_state(state_file, L=None)
    ok, why = ar.tap_state_ok(23088, None, {})
    assert ok is True


# ══ _state_verified_at ═════════════════════════════════════════════

def test_verified_at_missing_is_zero(state_file, tmp_path):
    monkey_free = state_file  # STATE 指向不存在文件
    assert ar._state_verified_at() == 0.0


def test_verified_at_reads_value(state_file):
    _write_state(state_file, verified_at=123.5)
    assert ar._state_verified_at() == pytest.approx(123.5)


# ══ verify_tap：无 state 拒绝 / 成功刷新 verified_at ════════════════

def test_verify_tap_without_state(state_file):
    ok, msg = ar.verify_tap(23088)
    assert ok is False
    assert '无 state' in msg


def test_verify_tap_success_refreshes_verified_at(state_file, monkeypatch):
    st = _write_state(state_file, verified_at=0)
    before = ar._state_verified_at()

    class _R:
        stdout = '[OK] 通道完成: counter=1 errcode=0x0 stage=0x21 耗时21ms\n' \
                 '[+] c.f 已还原 + flag/target 已清（窗口 21ms）'

    monkeypatch.setattr(ar.subprocess, 'run', lambda *a, **k: _R())
    ok, msg = ar.verify_tap(23088)
    assert ok is True
    st2 = json.loads(state_file.read_text(encoding='utf-8'))
    assert st2['verified_at'] > before


def test_verify_tap_failure_keeps_state(state_file, monkeypatch):
    _write_state(state_file, verified_at=7.0)

    class _R:
        stdout = '[!] 1.5s 未命中: stage=0x0（strfind 未被调用）counter=0'

    monkeypatch.setattr(ar.subprocess, 'run', lambda *a, **k: _R())
    ok, msg = ar.verify_tap(23088)
    assert ok is False
    st2 = json.loads(state_file.read_text(encoding='utf-8'))
    assert st2['verified_at'] == pytest.approx(7.0)   # 失败不刷新


def test_main_guard_exists():
    """循环必须在 main() 里且有 __main__ 守卫（事故回归锚）。"""
    src = Path(ar.__file__).read_text(encoding='utf-8')
    assert "if __name__ == '__main__':" in src
    assert 'def main():' in src
    # 顶层不得再有 while True（模块 import 即跑 = 事故复现）
    top = src.split("def main():")[0]
    assert 'while True' not in top
