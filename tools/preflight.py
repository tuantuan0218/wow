# -*- coding: utf-8 -*-
# preflight.py — 产线改动后的一键预检（零进程、不碰真实游戏）
#
# 为什么存在（2026-11-29 复盘）：
#   三天里 buff_keeper 改了 21 次，其中多个 bug（元组漏改崩死、INPUT 32B 静默失败、
#   GCD 吞键、调度饿死）本可在零进程下用断言拦住。每次都是「改完直接挂到游戏上看效果」，
#   于是把本该在本地 2 秒发现的问题拖到活体验证才发现。
#   本脚本把现有离线自测串成一道门：改完产线代码先跑它，全绿再上游戏。
#
# 覆盖：
#   · 全 tools/*.py 语法编译
#   · wininput INPUT 结构体尺寸（x64=40B）
#   · selftest_buff_keeper（16 项：GCD/比例/具名返回/轮转/发键/编码）
#   · _verify_v46（shellcode 长度/跳转边界）
# （selftest_pbrotate_tap 已随 pbrotate_tap.py 移档 archive/tools_probes/retired_20261209/，2026-12-11）
#
# 用法: python preflight.py            # 全跑，任一失败退出码非 0
#       python preflight.py --fast     # 跳过较慢的 shellcode 反汇编
import sys, os, subprocess, glob

sys.stdout.reconfigure(encoding='utf-8', errors='replace')   # 自己的输出也别踩 GBK 坑
HERE = os.path.dirname(os.path.abspath(__file__))
PY = sys.executable
FAST = '--fast' in sys.argv
results = []


def run(label, args, cwd=HERE):
    p = subprocess.run([PY] + args, cwd=cwd, capture_output=True, text=True,
                       encoding='utf-8', errors='replace')
    tail = (p.stdout or '') + (p.stderr or '')
    ok = p.returncode == 0
    results.append((label, ok, tail.strip().splitlines()[-1] if tail.strip() else ''))
    print(f"{'[OK]  ' if ok else '[FAIL]'} {label}")
    return ok


print('═══ preflight：产线改动后先跑这个 ═══\n')

# 1. 语法编译（所有已跟踪 + 磁盘上的 tools py）
print('[1/5] 语法编译')
bad = []
_files = sorted(glob.glob(os.path.join(HERE, '*.py')))
for _i, f in enumerate(_files):
    try:
        p = subprocess.run([PY, '-m', 'py_compile', f], capture_output=True, timeout=30)
        if p.returncode != 0:
            bad.append(os.path.basename(f))
    except subprocess.TimeoutExpired:
        bad.append(os.path.basename(f) + ' TIMEOUT')
    if _i % 25 == 0:                      # 每 25 文件报进度，防空静默被门禁判死
        print(f'  ...{_i}/{len(_files)}', flush=True)
results.append(('语法编译', not bad, f'{len(bad)} 个失败' if bad else ''))
print(f"  {'[OK]  ' if not bad else '[FAIL]'} 语法编译" + (f' —— {bad}' if bad else ''))

# 2. luaenv 层级自洽（两个上层都继承它，原语一致）
print('[2/5] luaenv 读取层')
run('luaenv 继承自洽', ['-c',
    'import sys; sys.path.insert(0,"."); '
    'import luaenv, pbread, wowtap_precheck; '
    'assert issubclass(pbread.GlobalReader, luaenv.MemReader); '
    'assert issubclass(wowtap_precheck.Proc, luaenv.MemReader); '
    'assert all(hasattr(luaenv.MemReader,m) for m in ("rd","q","b1","u32","alive","ptr_valid")); '
    'print("inherit OK")'])

# 2b. wininput 结构体
print('[2/5] wininput INPUT 尺寸')
run('wininput.ensure_input_size', ['-c',
    'import sys; sys.path.insert(0,"."); import wininput; '
    'n=wininput.ensure_input_size(); print("INPUT=",n); assert n==40'])

# 3. buff_keeper 回归（含导入冒烟：真实执行模块顶层，抓 NameError/初始化错误）
print('[3/5] buff_keeper 回归')
run('buff_keeper 导入冒烟', ['-c',
    'import sys; sys.argv=["buff_keeper.py","1"]; sys.path.insert(0,"."); '
    'import buff_keeper as bk; '
    'assert bk.GCD >= 1.5; '
    'assert bk.ensure_input_size() if hasattr(bk,"ensure_input_size") else True; '
    'st = bk.read_state(); assert hasattr(st,"missing"); print("smoke OK")'])
run('selftest_buff_keeper', ['selftest_buff_keeper.py'])

# 4.（pbrotate_tap 门禁已移档，段位空缺，编号保留避免全文件改号）

# 5. shellcode（较慢，--fast 可跳）
print('[5/5] shellcode 校验')
if FAST:
    print('  [SKIP] --fast')
else:
    run('_verify_v46 shellcode', ['_verify_v46.py'])

print('\n' + '=' * 50)
fails = [r for r in results if not r[1]]
if not fails:
    print(f'PREFLIGHT ALL GREEN ({len(results)} 项)')
    sys.exit(0)
else:
    print(f'PREFLIGHT FAILED: {len(fails)}/{len(results)}')
    for label, _, tail in fails:
        print(f'  ✗ {label}: {tail}')
    sys.exit(1)
