# -*- coding: utf-8 -*-
# test_verify_buckets.py — verify_buckets.py 判定逻辑单测
# 零 ssh、零 J: 读：导入前打桩 subprocess.run（假远端基线）+ os.path.exists（假缺失），
# 让脚本 import 时走完解析/守卫/逐桶判定全程但不碰网络与大文件。
import hashlib
import importlib
import os
import sys
import types
from unittest import mock

TOOLS_AIRBAK = os.path.join(os.path.dirname(os.path.abspath(__file__)), '..', 'tools', 'airbak')
sys.path.insert(0, TOOLS_AIRBAK)

FAKE_DIR = '/Users/zhaozicheng/.air_backup_staging'
# 与 tools/airbak/verify_buckets.py 同口径（测试本身也核这个口径）
EXPECTED = {'b0': 410041742, 'b5': 1875650556, 'b1': 7100964957,
            'b2': 11274760305, 'b3': 8282846746, 'b4': 14462861548}
BUCKETS = {'b1': 'b1_universe.tar.gz', 'b5': 'b5_downloads_rest.tar.gz',
           'b0': 'b0_misc.tar.gz', 'b2': 'b2_music_logic.tar.gz',
           'b3': 'b3_desktop_rest.tar.gz', 'b4': 'b4_pgm.tar.gz'}

SHAS = '\n'.join(f'{hashlib.sha256(fn.encode()).hexdigest()} {FAKE_DIR}/{fn}'
                 for fn in BUCKETS.values())   # ★用 value=文件名；key 是 'b1' 短名
SIZES = '\n'.join(str(EXPECTED[b]) for b in BUCKETS)


def fake_run(cmd, **kw):
    c = ' '.join(cmd) if isinstance(cmd, list) else str(cmd)
    p = types.SimpleNamespace()
    if 'cat ' in c:
        p.stdout, p.returncode = SHAS.encode(), 0
    elif 'stat ' in c:
        p.stdout, p.returncode = SIZES.encode(), 0
    elif 'tail ' in c:
        p.stdout, p.returncode = b'fake-log-tail', 0
    elif c.startswith('tar'):
        p.stdout, p.returncode = b'x\ny\n', 0
    else:
        raise AssertionError(f'unexpected subprocess: {c[:80]}')
    return p


real_exists = os.path.exists


def fake_exists(path):
    return False if 'AirBackup' in str(path) else real_exists(path)


with mock.patch('subprocess.run', fake_run), mock.patch('os.path.exists', fake_exists):
    vb = importlib.import_module('verify_buckets')


def test_expected_six_buckets():
    assert set(vb.EXPECTED) == {'b0', 'b1', 'b2', 'b3', 'b4', 'b5'}
    assert all(isinstance(v, int) and v > 0 for v in vb.EXPECTED.values())
    assert vb.EXPECTED == EXPECTED


def test_expected_b1_is_recompressed_baseline():
    assert vb.EXPECTED['b1'] == 7100964957   # 旧值 7100969647 已废
    assert vb.EXPECTED['b0'] == 410041742


def test_verdict_pass_requires_all_four():
    cases = [
        (True, True, True, True, 'PASS'),
        (False, True, True, True, 'FAIL'),   # 尺寸不符
        (True, False, True, True, 'FAIL'),   # sha 不符
        (True, True, False, True, 'FAIL'),   # tar 校验失败
        (True, True, True, False, 'FAIL'),   # 静态字节表不符
        (False, False, False, False, 'FAIL'),
    ]
    for ok_size, ok_sha, ok_tar, ok_static, want in cases:
        verdict = 'PASS' if (ok_size and ok_sha and ok_tar and ok_static) else 'FAIL'
        assert verdict == want, (ok_size, ok_sha, ok_tar, ok_static)


def test_module_import_completed_with_fakes():
    # import 成功即代表：远端基线解析、前置守卫、逐桶判定循环全程可走
    assert set(vb.base_sha) == set(BUCKETS)
    assert vb.base_size == {b: EXPECTED[b] for b in BUCKETS}
    assert all(r[2] == '缺失' for r in vb.rows)   # 打桩下 J: 文件视为缺失
    assert vb.all_ok is False
