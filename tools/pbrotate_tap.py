# -*- coding: utf-8 -*-
# pbrotate_tap.py — PBRotate 决策层 → tap 直发（产线主环）
#
# ══ 定位 ══
# HANDOFF 唯一未接项（HANDOFF.md:1749「PBRotate 决策层对接 tap 直发未做」）。
# 取代旧的「色块 → 截屏 OCR → SKILLMASK 序号 → keybd_event 发键」通道：
#   · 决策源：内存直读 _G.PBRNextSpellID（spellId 原值，非序号）
#   · 施法口：unlocker.py cast → flash_tap call → CastSpellByID
#   · 发键：0（不再有 keybd_event / PostMessage / GCD 吞键问题）
#
# ══ 色块通道现状（2026-11-30 勘误，取代下方 11-26 定案块）══
# 11-26「色块被彻底移除」已被后续提交推翻，现行真相：
# 1) 11-28 AddOns.txt 已改回 PixelBridge: enabled —— 网格活着且在刷新
#    （PixelBridgeDB 在全局表 + dotsecs 实时变，pbread/实测双证）。
# 2) 38d43d1 重新加回了战斗态交叉校验（本文件下方门禁 2：色块只反否，
#    unknown 不阻塞）——勿再按本文件旧头注释删它。
# 3) 9a5989d 根治了 11-26 的根因：grab() 单锚被游戏内其他品红 UI 劫持
#    → CAL_MISSING；现全帧 + 多候选试解，once 可靠。
# 4) 决策源仍是内存直读 PBRNextSpellID（下方旧定案块的这部分仍有效）。
#
# ══ 旧定案块（2026-11-26，仅存档勿按此执行）══
# 1) 本 boot pixelbridge once 恒 CAL_MISSING（全屏品红像素 72 个散点，CAL 块需
#    ~1400px）→ 色块恒 null → 原门禁 fail-closed 永远拒施法 = 产线不可用
# 2) 色块必须游戏前台（mss 抓不到后台窗口），前台切换/遮挡/缩放/OCR 任一层失败即停摆
# 3) PBRotate 已经把决策写成 Lua 全局，直接读原值一步到位，无 OCR 失败面
#
# ══ 战斗门禁为什么取消（重要，勿再补回色块门禁）══
# PBRotate.lua:726 实证：
#   if not ENABLED or not inCombat or not hasTarget or targetDead then
#     _G.PBRNextSpellID = 0
# 即「PBRNextSpellID != 0」⟺ ENABLED + 战斗中 + 有活目标 + decide() 判定该打。
# 战斗态由游戏内 UnitAffectingCombat 判定（比外部截屏准，且 secret-safe）。
# 且冷却/GCD 已在 PBRotate.cooldownState 内处理（≤2s GCD 视为 ready）。
# 所以本环只需 Python 侧补充：存活检查 / 新 dump 检查 / keymux.stamp() / 最小间隔。
#
# ══ 安全边界（不放松）══
# · 只施 PBRotate 说该施的（!=0），绝不猜；决策源读不到（插件未加载/未进世界）
#   → 直接停，不 fallback 到任何盲打路径
# · 靶仍走 wowtap_precheck 白名单（CastSpellByID 包装器 0x6965e0 = OK）
# · 一次会话 arm 一次，结束必 disarm（try/finally）
# · 每 patch 窗口 ~21ms，call 后立即还原 c.f
#
# ══ 用法 ══
#   python pbrotate_tap.py <pid> dry            # 只读观测：打印决策流，不施法
#   python pbrotate_tap.py <pid> run            # 产线主环（Ctrl+C 收尾自动 disarm）
#   python pbrotate_tap.py <pid> run --once     # 只跑一拍（自检用）
#   python pbrotate_tap.py <pid> run --max 20   # 最多施法 20 次后退出
import argparse, json, os, subprocess, sys, time

HERE = os.path.dirname(os.path.abspath(__file__))
sys.path.insert(0, HERE)
sys.stdout.reconfigure(encoding='utf-8', errors='replace')

import pbread
import unlocker

# PBRotate 技能表基值 spellId（PBRotate.lua:225-237 的 ids[1]）
SPELL_NAMES = {
    589: '暗言术：痛',
    2944: '噬灵瘟疫',
    15286: '吸血鬼拥抱',
    8092: '心灵震爆',
}

POLL_S = 0.10        # 决策轮询间隔（PBRotate 每拍 0.25s 更新导出）
GCD_THROTTLE_S = 1.6     # GCD 门禁：两次施法最小间隔（GCD 1.5s + 抖动余量，
                         # 与 pixelbridge.SKILL_MIN_GAP 同口径，2026-11-11 定案）


def log(msg):
    print(f'{time.strftime("%H:%M:%S")} {msg}', flush=True)


class TapLoop:
    def __init__(self, pid, max_casts=0, dry=False, gr=None):
        self.pid = pid
        self.max_casts = max_casts
        self.dry = dry
        # gr 可注入（离线单元测试用 stub，不必真进程）
        self.gr = gr if gr is not None else pbread.GlobalReader(pid, verbose=False)
        self.cast_clo = None
        self.n_casts = 0
        self.n_zero = 0
        self.n_reject_contra = 0     # 被「色块反否」拒掉的次数
        self.n_reject_gcd = 0        # 被 GCD 门禁拒掉的次数
        self.last_cast_t = 0.0
        self.last_spell = 0
        self.t_start = time.time()
        self._dump_t = unlocker.latest_dump()

    # ── 环境自检 ─────────────────────────────────────────────
    def preflight(self):
        if not self.gr.alive():
            log('[!!] 进程已死')
            return False
        if not self.gr.L:
            log('[!!] L 未找到（角色未进世界）')
            return False
        # 决策源存在性：PBRotate 是否加载
        tt, _v = self.gr.read('PBRNextSpellID')
        if tt is None:
            log('[!!] 全局 PBRNextSpellID 不存在 → PBRotate 未加载/未启用。')
            log('     游戏内插件列表勾选 PBRotate（及其依赖），/reload 后重试。')
            return False
        log(f'[=] 决策源就绪 PBRNextSpellID tt={tt} '
            f'（当前值 {self.gr.read_number("PBRNextSpellID")!r}）')
        # DoT 秒数（可选，仅诊断用；不可读不阻塞）
        ds = self.gr.read_string('PBRDotSecs')
        log(f'[=] PBRDotSecs = {ds!r}')
        return True

    def new_dump(self):
        d = unlocker.latest_dump()
        if d and (self._dump_t is None or d[1] > self._dump_t[1]):
            return d
        return None

    # ── 单拍 ─────────────────────────────────────────────────
    def tick(self):
        """→ 'idle' / 'cast' / 'skip' / 'dead'"""
        if not self.gr.alive():
            return 'dead'
        d = self.new_dump()
        if d:
            log(f'[!!] 出现新 crash dump: {d[0]} —— 立即停环')
            return 'dead'
        cur = self.gr.read_number('PBRNextSpellID')
        if cur is None:
            # 缓存失效 / 变量消失 → 重定位一次，仍无则视为插件掉了
            # ★2026-12-10：pbread.refresh 修复后 L 不变时不再隐式清缓存；
            #   这里要的是强制失效（/reload 同 L 的 nil 缓存必须丢）。
            try:
                self.gr._cache.clear()
            except Exception:
                pass
            self.gr.refresh()
            cur = self.gr.read_number('PBRNextSpellID')
            if cur is None:
                log('[!!] PBRNextSpellID 读不到（插件卸载/reload？）')
                return 'dead'
        spell = int(round(cur))
        if spell == 0:
            self.n_zero += 1
            return 'idle'
        # 决策非 0：PBRotate 说该打这个（其内部已判 inCombat/有活目标/目标未死）
        name = SPELL_NAMES.get(spell, f'unknown({spell})')
        now = time.time()
        # ── 门禁 1：GCD 门禁（1.6s 节流）──────────────────────
        if now - self.last_cast_t < GCD_THROTTLE_S:
            self.n_reject_gcd += 1
            return 'skip'
        # ── 门禁 2：战斗态交叉校验（反向否决）─────────────────
        # 主判据 = 决策源（游戏内 UnitAffectingCombat 真值，高可信）；
        # 色块 = 低质量旁证（CAL_MISSING / 后台时读不到）。
        # 设计：只在「色块明确读到脱战」时否决施法（暴露决策源陈旧/卡死）；
        #       色块 unknown 不阻塞——否则回到 CAL_MISSING 永久停摆的老坑。
        combat = unlocker.read_combat(self.pid)
        if combat == 'ooc':
            self.n_reject_contra += 1
            log(f'[!] 门禁否决：色块明确脱战但决策非 0（{spell}）'
                f'——决策源可能陈旧，拒绝施法')
            return 'skip'
        gate_note = ('combat' if combat == 'combat'
                     else f'unknown→以决策源为准({combat})')
        if self.dry:
            log(f'[dry] 决策 {spell}({name})  门禁={gate_note} —— 不施法')
            self.last_cast_t = now
            self.last_spell = spell
            return 'cast'
        ok = self.do_cast(spell, name, gate_note)
        self.last_cast_t = now
        self.last_spell = spell
        return 'cast' if ok else 'skip'

    def do_cast(self, spell, name, gate_note=''):
        try:
            if self.cast_clo is None:
                clo = unlocker.find_cast_closure(self.pid)
                if not clo:
                    log('[!!] CastSpellByID 闭包未找到')
                    return False
                self.cast_clo = clo
                log(f'[=] CastSpellByID 闭包 = {clo:#x}')
            elif not self.gr.alive():
                return False
            # 复用 unlocker 已验证的施法链（ensure_arm + flash_tap call + 存活/dump 检查
            # + keymux.stamp），不在这里重复实现一遍
            ok = unlocker.cast_once(self.pid, spell, cast_clo=self.cast_clo,
                                    gate=False)
            if ok:
                self.n_casts += 1
                log(f'[OK] #{self.n_casts} cast {spell}({name}) 干净返回  '
                    f'[门禁: {gate_note}]')
            else:
                log(f'[!] cast {spell}({name}) 未干净返回（见上方 stage）')
            return ok
        except (SystemExit, Exception) as e:
            log(f'[!!] do_cast 中止: {e}')
            return False

    # ── 主循环 ───────────────────────────────────────────────
    def run(self, once=False):
        if not self.preflight():
            return 2
        arm_at = time.time()
        log('=== 决策轮询开始（脱战/无目标时 PBRNextSpellID=0 属正常）===')
        try:
            while True:
                st = self.tick()
                if st == 'dead':
                    return 3
                if once:
                    log(f'[=] --once 单拍结果: {st}')
                    return 0
                if self.max_casts and self.n_casts >= self.max_casts:
                    log(f'[=] 已达 --max {self.max_casts}，收尾')
                    return 0
                time.sleep(POLL_S)
        except KeyboardInterrupt:
            log('[=] Ctrl+C 收尾')
            return 0
        finally:
            el = time.time() - arm_at
            log(f'=== 统计: {el:.0f}s  施法 {self.n_casts} 次  '
                f'空决策拍 {self.n_zero}  '
                f'GCD拒绝 {self.n_reject_gcd}  色块反否 {self.n_reject_contra} ===')
            unlocker.op_disarm(self.pid)


def main():
    ap = argparse.ArgumentParser(description='PBRotate 决策 → tap 直发')
    ap.add_argument('pid', type=int)
    ap.add_argument('cmd', choices=['dry', 'run', 'check'])
    ap.add_argument('--once', action='store_true', help='只跑一拍')
    ap.add_argument('--max', type=int, default=0, help='最多施法次数（0=不限）')
    a = ap.parse_args()

    if a.cmd == 'check':
        gr = pbread.GlobalReader(a.pid, verbose=True)
        print(f'BASE={gr.BASE:#x}  L={gr.L:#x}  alive={gr.alive()}')
        for n in ('PBRNextSpellID', 'PBRDotSecs', 'FlashTapDriverDB',
                  'PixelBridgeDB', 'SLASH_PBRNEXT1'):
            print(' ', gr.describe(n))
        return 0

    loop = TapLoop(a.pid, max_casts=a.max, dry=(a.cmd == 'dry'))
    return loop.run(once=a.once)


if __name__ == '__main__':
    sys.exit(main())
