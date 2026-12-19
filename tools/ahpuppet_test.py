# -*- coding: utf-8 -*-
# ahpuppet_test.py — AHPuppet 重启后验收脚本（先查节点 → 写 1 → 读 ACK → 写 3 → 读 ACK → 写 9）
#
# 前提：游戏已重启（或 /reload）并加载 AHPuppet 插件；角色在世界里、靠近拍卖师。
# 铁律：AHP_CMD 节点不存在/非 number → 明确报错退出，绝不瞎写。
#
# 用法: python ahpuppet_test.py [pid] [--interact]
#   pid 省略 → 自动找唯一 Wow.exe 进程。
#   --interact 默认只测命令 1（TargetUnit）；加 --interact 再测命令 3（Target+Interact）。
#   收尾始终写 9 清零。
import sys, os, subprocess, re, time

HERE = os.path.dirname(os.path.abspath(__file__))
if HERE not in sys.path:
    sys.path.insert(0, HERE)
from ahpuppet import AHPuppet, CMD_TARGET, CMD_TARGET_INTERACT, CMD_CLEAR


def find_wow_pid():
    """用 tasklist 找唯一 Wow.exe PID；0 个或多个 → None（要求显式传 pid）。"""
    try:
        r = subprocess.run(['tasklist', '/FI', 'IMAGENAME eq Wow.exe', '/FO', 'CSV', '/NH'],
                           capture_output=True, text=True, encoding='utf-8', errors='replace')
    except Exception as ee:
        print(f'[FAIL] tasklist 调用失败: {ee}')
        return None
    pids = []
    for line in (r.stdout or '').splitlines():
        m = re.match(r'^"Wow\.exe","(\d+)"', line.strip())
        if m:
            pids.append(int(m.group(1)))
    if len(pids) != 1:
        print(f'[FAIL] Wow.exe 进程数={len(pids)}（{pids}）→ 请显式传 pid')
        return None
    return pids[0]


def main():
    sys.stdout.reconfigure(encoding='utf-8', errors='replace')
    args = [a for a in sys.argv[1:] if not a.startswith('--')]
    do_interact = '--interact' in sys.argv
    pid = int(args[0]) if args else find_wow_pid()
    if not pid:
        return 2
    print(f'[1] 连接 pid={pid} ...')
    try:
        p = AHPuppet(pid, verbose=True)
    except Exception as ee:
        print(f'[FAIL] 连接失败: {ee}')
        return 2
    if not p.L:
        print('[FAIL] pbread L=None（71542 锚槽 0x81c87b8 未命中或进程未进世界）')
        return 2
    print(f'    L={p.L:#x} BASE={p.BASE:#x}')

    # 节点存在性 + 类型预检（缺 AHP_CMD 就退出，不写）
    try:
        nk = p.node_addr('AHP_CMD')
    except Exception as ee:
        print(f'[FAIL] {ee}')
        print('       处置：确认 AHPuppet 已部署到 AddOns 并已重启游戏/ /reload；'
              '进世界后插件顶层才会注册 _G.AHP_CMD')
        return 3
    tt = p.b1(nk, 8)
    if tt != 3:
        print(f'[FAIL] AHP_CMD 节点 @{nk:#x} tt={tt}（期望 3=number）→ 拒绝写入')
        return 3
    print(f'[2] AHP_CMD node=@{nk:#x} tt=3 OK')
    st = p.status()
    print(f'    初始状态: {st}')
    if st.get('AHP_VER') is None:
        print('[WARN] AHP_VER 缺读——插件可能不是 AHPuppet 或加载不完整')
    for k in ('AHP_ACK', 'AHP_SEQ'):
        if not isinstance(st.get(k), (int, float)):
            print(f'[FAIL] {k} 不存在或非 number → 拒绝继续')
            return 3

    rc = 0
    steps = [(CMD_TARGET, '命令1 TargetUnit')]
    if do_interact:
        steps.append((CMD_TARGET_INTERACT, '命令3 TargetUnit+InteractUnit'))

    for cmd, label in steps:
        print(f'[3] 写 AHP_CMD={cmd}（{label}）...')
        try:
            r = p.send_cmd(cmd, wait=3.0)
        except Exception as ee:
            print(f'[FAIL] {label} 写入/等待异常: {ee}')
            rc = 4
            break
        print(f'    {r}')
        if not r['executed']:
            print(f'[FAIL] {label} 超时：AHP_SEQ 未增长（插件 OnUpdate 没跑？）')
            rc = 4
            break
        if not r['ack_ok']:
            print(f'[FAIL] {label} 回执异常 ACK={r["ack"]}（预期 {10 if cmd == 1 else (30, 31, 32)}）')
            rc = 5
            break
        if r['ack'] not in (10, 30):
            print(f'[WARN] {label} 动作失败回执 ACK={r["ack"]} msg={r["msg"]!r}')
            rc = 5
        else:
            print(f'[OK] {label} ACK={r["ack"]} msg={r["msg"]!r}')
        # 命令间隔：清 0 并等一个轮询周期让插件 lastCmd 复位
        try:
            p.write_number('AHP_CMD', 0)
            time.sleep(0.25)
        except Exception as ee:
            print(f'[WARN] 清 AHP_CMD=0 失败: {ee}')

    # 收尾：写 9 清零（若 AHP_SEQ 存在）
    print('[4] 写 AHP_CMD=9 清零 ...')
    try:
        r = p.send_cmd(CMD_CLEAR, wait=2.0)
        print(f'    {r}')
        if not (r['executed'] and r['ack'] == 90):
            print('[WARN] 清零回执异常')
            rc = rc or 6
    except Exception as ee:
        print(f'[WARN] 清零异常: {ee}')
    print(f'    最终状态: {p.status()}')
    print('TEST ' + ('PASS' if rc == 0 else f'FAIL(rc={rc})'))
    return rc


if __name__ == '__main__':
    sys.exit(main())
