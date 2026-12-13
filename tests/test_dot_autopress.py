"""dot_autopress.decide 判据单测（纯函数，不碰 IO/内存/按键）。

增量92（2026-12-04 用户定案）口径：「插件点名哪个技能就按哪个键」
  · nxt=589  → 按 5（痛）
  · nxt=2944 → 按 6（噬灵瘟疫）
  · nxt=15286→ 按 7（吸血鬼拥抱）
  · nxt=8092 → 按 8（心灵震爆）
  · nxt=0    → 等（GCD 中，硬按会被吞；03:46 实证）
  · 未知技能 → 不按，不猜
公共门：fresh/BPState/未死/combat/has_target/frd∈{0,'?'}/账编码合法
"""
from __future__ import annotations

import sys
import time
import os
from pathlib import Path

import pytest

ROOT = Path(__file__).resolve().parents[1]
sys.path.insert(0, str(ROOT / "tools"))

import dot_autopress as da  # noqa: E402


def base_state(**kw):
    st = {
        'wall_ts': time.time(),
        'src': 'BPState',
        'fresh': True,
        'dead': False,
        'combat': True,
        'has_target': True,
        'frd': '0',
        'atk': '1',
        'enm': '1',
        'tfilter': '1',
        'tseen': ['[ERR:GetAuraDataByIndex(): Auras cannot be ac]'],
        'tgtdots': {'589': False, '2944': False, '15286': False},
    }
    st.update(kw)
    return st


# ══ 跟随 nxt：四键映射 ═══════════════════════════════════════════════

@pytest.mark.parametrize('nxt,dotsecs,expect_skill,expect_key', [
    (2944,  '170000', 2944,  '6'),   # 有痛、瘟疫缺 → 按 6
    (15286, '172300', 15286, '7'),   # 有痛有瘟、拥抱缺 → 按 7
    (8092,  '172321', 8092,  '8'),   # 三 DoT 都在 → 打心爆
])
def test_follow_plugin_decision(nxt, dotsecs, expect_skill, expect_key):
    skill, why = da.decide(base_state(), dotsecs=dotsecs, nxt=nxt)
    assert skill == expect_skill, why
    assert expect_key in why


def test_pain_manual_skip():
    """★用户 12-10 定案：痛=手动（键 5 现为灭的翻页宏）。
    nxt=589 → 跳过不按、不喂退避；痛补上后插件自动续走。"""
    skill, why = da.decide(base_state(), dotsecs='000000', nxt=589)
    assert skill is None, why
    assert '痛=手动' in why
    assert 589 not in da.SKILL_KEY


def test_wait_when_gcd_active():
    """nxt=0 = GCD 中（decide 冻结导出）→ 硬按会被服务器吞（03:46 实证）。"""
    skill, why = da.decide(base_state(), dotsecs='000000', nxt=0)
    assert skill is None
    assert '等' in why


# ══ 规则C v2：星辰就绪按 9；否则三 DoT 全在位 → 按 0 填充 ══════════

def test_star_pressed_when_ready_and_idle():
    """星辰就绪（PBSTARCD=0）+ nxt=0 持续超 GCD → 按 9（键 9=MAB6B5=星辰实锤）。"""
    skill, why = da.decide(base_state(), dotsecs='172321', nxt=0,
                           nxt_zero_for=da.NINE_MIN_IDLE + 0.1, star_left=0, swd_left=30,
                           mb_left=5)
    assert skill == da.STAR_PRESS_ID, why
    assert '按 9' in why


def test_swd_priority_over_star():
    """灭（键[，18s无血量门，用户定案）就绪时优先于星辰——PRIOR_ORDER 口径。"""
    skill, why = da.decide(base_state(), dotsecs='172321', nxt=0,
                           nxt_zero_for=5.0, star_left=0, swd_left=0)
    assert skill == da.SWD_PRESS_ID, why
    assert '按 [' in why


def test_swd_bootstrap_when_no_account():
    """swd_left=None 且星辰可读不在就绪 → 灭引导施法建账（按 [）。"""
    skill, why = da.decide(base_state(), dotsecs='172321', nxt=0,
                           nxt_zero_for=5.0, star_left=30, swd_left=None)
    assert skill == da.SWD_PRESS_ID, why


def test_swd_on_cd_falls_to_star():
    """灭在 CD（剩 10s）→ 轮到星辰。"""
    skill, why = da.decide(base_state(), dotsecs='172321', nxt=0,
                           nxt_zero_for=5.0, star_left=0, swd_left=10, mb_left=5)
    assert skill == da.STAR_PRESS_ID, why


def test_swd_priority_over_filler():
    """灭/星辰都不可判（None）→ 灭引导仍优先于填充。"""
    skill, why = da.decide(base_state(), dotsecs='172321', nxt=0,
                           nxt_zero_for=5.0, star_left=None, swd_left=None)
    assert skill == da.SWD_PRESS_ID, why


def test_star_priority_over_filler():
    """星辰就绪时优先于填充（旧版把星辰当填充乱放=用户投诉根源）。"""
    skill, _ = da.decide(base_state(), dotsecs='172321', nxt=0,
                         nxt_zero_for=5.0, star_left=0, swd_left=30, mb_left=5)
    assert skill == da.STAR_PRESS_ID


def test_filler_key0_when_all_dots_up():
    """痛/瘟/拥 都在账 + nxt=0 持续超 GCD 且星辰在 CD → 按 0 填充。
    star None 已归第④层建账盲按，由 test_star_bootstrap_when_no_account 覆盖。"""
    skill, why = da.decide(base_state(), dotsecs='172321', nxt=0,
                           nxt_zero_for=da.NINE_MIN_IDLE + 0.1,
                           star_left=30, swd_left=30, mb_left=5)
    assert skill == da.FILL_PRESS_ID, why
    assert '按 0' in why


def test_no_filler_when_gcd_just_started():
    """nxt=0 只在 GCD 内闪烁（< 1.6s）→ 不按，避免每次自己按键后重按。"""
    skill, why = da.decide(base_state(), dotsecs='172321', nxt=0,
                           nxt_zero_for=0.3, star_left=0, swd_left=30)
    assert skill is None
    assert '等' in why


def test_no_filler_when_any_dot_missing():
    """三 DoT 必须全在位；任一段为 00 → 不按 0（让插件继续点名 DoT）。"""
    for ds in ('002321', '170021', '172300'):
        skill, why = da.decide(base_state(), dotsecs=ds, nxt=0,
                               nxt_zero_for=5.0, star_left=30,
                               swd_left=10)
        assert skill is None, ds


def test_no_filler_when_plugin_still_has_skill():
    """插件还在点名技能 → 按技能，不按 9/0。"""
    skill, why = da.decide(base_state(), dotsecs='172321', nxt=8092,
                           nxt_zero_for=5.0, star_left=0)
    assert skill == 8092, why


def test_unknown_skill_not_pressed():
    """插件点名表外技能 → 不按，不猜。"""
    skill, why = da.decide(base_state(), dotsecs='000000', nxt=12345)
    assert skill is None
    assert '未知技能' in why


def test_phantom_positive_tgtdots_does_not_block():
    """★假阳性地雷：tgtdots[2944]=True 只是你【收到】的瘟疫，不影响跟随 nxt。"""
    skill, why = da.decide(base_state(tgtdots={'589': True, '2944': True,
                                               '15286': False}),
                           dotsecs='170000', nxt=2944)
    assert skill == 2944, why


def test_enm_zero_does_not_block_when_frd_zero():
    """enm 不能当门：活跃战斗中也出现过 enm='0'（reaction 语义）。"""
    skill, why = da.decide(base_state(enm='0', atk='1', frd='0'),
                           dotsecs='170000', nxt=2944)
    assert skill == 2944, why


def test_secret_frd_conservative_judge():
    """frd='?'（secret 读失败）→ 保守判断，不伪造友善。"""
    skill, why = da.decide(base_state(frd='?'), dotsecs='170000', nxt=2944)
    assert skill == 2944, why


def test_no_press_when_friendly():
    skill, why = da.decide(base_state(frd='1', enm='0'), dotsecs='170000', nxt=2944)
    assert skill is None
    assert '友善' in why


# ══ 公共门 ═══════════════════════════════════════════════════════

@pytest.mark.parametrize('kw,dotsecs,needle', [
    ({'combat': False}, '000000', '脱战'),
    ({'has_target': False}, '000000', '无目标'),
    ({'dead': True}, '000000', '死亡'),
    ({'fresh': False}, '000000', 'fresh'),
    ({'src': 'BuffProbeDB'}, '000000', '兜底'),
    ({'frd': '-'}, '000000', '目标门'),
    ({'frd': None}, '000000', '目标门'),
    ({}, '00', '账编码异常'),
    ({}, '', '账编码异常'),
    ({}, None, '账编码异常'),
])
def test_blocked_cases(kw, dotsecs, needle):
    skill, why = da.decide(base_state(**kw), dotsecs=dotsecs, nxt=2944)
    assert skill is None, why
    assert needle in why


def test_stale_state_blocked():
    st = base_state(wall_ts=time.time() - 10)
    skill, why = da.decide(st, dotsecs='000000', nxt=2944)
    assert skill is None
    assert '陈旧' in why


def test_key_map_matches_bindings():
    """键位与 bindings-cache.wtf 实证一致：
    bind 6 MULTIACTIONBAR6BUTTON2 / 7 ...BUTTON3 / 8 ...BUTTON4
    ★2026-12-08 键位实锤：键 9（MAB6B5）= 星辰碎片（非填充），填充改按 0。
    ★2026-12-10 用户定案：键 5 = 灭的翻页宏（不再用于施法），痛=手动已移除。"""
    assert 589 not in da.SKILL_KEY
    assert da.SKILL_KEY[2944][0] == '6'
    assert da.SKILL_KEY[15286][0] == '7'
    assert da.SKILL_KEY[8092][0] == '8'
    assert da.SKILL_KEY[da.STAR_PRESS_ID][0] == '9'
    assert da.SKILL_KEY[da.FILL_PRESS_ID][0] == '0'
    for key in ('6', '7', '8', '9', '0'):
        assert key in da.VK

def test_swd_bootstrap_wins_over_star():
    """灭未建账时不能证明灭在 CD → 先灭 bootstrap，不越级打星辰（12-11 严格优先级）。"""
    skill, why = da.decide(base_state(), dotsecs='172321', nxt=0,
                           nxt_zero_for=5.0, star_left=0, swd_left=None, mb_left=5)
    assert skill == da.SWD_PRESS_ID, why


def test_star_bootstrap_when_no_account():
    """星辰未建账（998遮罩→None）→ 建账盲按 9（死锁根治层）。"""
    skill, why = da.decide(base_state(), dotsecs='172321', nxt=0,
                           nxt_zero_for=5.0, star_left=None, swd_left=10, mb_left=5)
    assert skill == da.STAR_PRESS_ID, why


# ══════════════════════════════════════════════════════════════════
# 拒绝原因早退（2026-12-08 用户报「判断速度太慢」）
#   背景实测：cd_channel.log 累积 5134 条 UIERR，42.3% 的拒绝不是 CD 问题
#   （被打断 2.7% / 距离 3.3% / 目标 10.6% / 移动 4.2% / 死亡 3.0% / 资源 3.9%）。
#   旧代码把它们全部当「按键链路故障」→ fail_streak → 20s 全局退避 /
#   blind_wait 翻倍 18-30s / MB_STALL 10s，这就是「判断慢」的主因。
#   本组单测锁住「读得到原因就分流、读不到就 fail-open」两条路径。
# ══════════════════════════════════════════════════════════════════

@pytest.mark.parametrize('msg,expect_in', [
    ('法术还没有准备好。',        '冷却未到'),
    ('技能还没有准备好。',        '冷却未到'),
    ('另外一个动作正在进行中',      '冷却未到'),
    ('被打断',                  '受击打断'),
    ('不能在移动中实施该动作',     '移动中'),
    ('距离太远。',              '距离太远'),
    ('你必须更加靠近该目标才能与之互动。', '距离太远'),
    ('无效的目标',              '目标无效'),
    ('你没有目标',              '目标无效'),
    ('目标已经死亡',            '目标无效'),
    ('法力值不足',              '资源不足'),
    ('你死了',                  '玩家死亡'),
])
def test_reject_classification(msg, expect_in):
    why = da.classify_reject(msg)
    assert expect_in in why, why


def test_dead_wins_over_cd():
    """「你死了」不应被当成 CD 退避（分类优先级）。"""
    assert '玩家死亡' in da.classify_reject('你死了')


def test_parse_diag_real_sample():
    """真实样本：n=1404;t=136776.3;msg=法术还没有准备好。"""
    n, msg, mn, sid = da.parse_diag({
        'PBUIERR': 'n=1404;t=136776.3;msg=法术还没有准备好。',
        'PBMBFAIL': 'n=180;t=136776.1;sid=10946',
    })
    assert n == 1404 and mn == 180 and sid == 10946
    assert msg == '法术还没有准备好。'


def test_parse_diag_unreadable_is_none():
    """读不到 = 不可判，绝不当作「无拒绝」。"""
    assert da.parse_diag({}) == (None, None, None, None)
    assert da.parse_diag({'PBUIERR': None}) == (None, None, None, None)


def _rcpt(uierr_n=10, mbfail_n=5):
    return ('d', None, {'uierr_n': uierr_n, 'mbfail_n': mbfail_n})


def test_early_exit_when_counter_increases():
    """UIERR 计数 +1 → 当场拿原因结案（不必等满窗口）。"""
    why = da.reject_reason('x', _rcpt(10), 11, '被打断', 5, 10946)
    assert why and '受击打断' in why


def test_no_exit_when_counter_unchanged():
    """计数没变 = 游戏没收到这次按键（GCD 吞键/前台丢键）→ 落回原超时分派。"""
    assert da.reject_reason('x', _rcpt(10), 10, '被打断', 5, 10946) is None


def test_mbfail_alone_triggers_early_exit():
    """只有 PBMBFAIL 增量（无 UIERR 文本）也能早退。"""
    why = da.reject_reason('x', _rcpt(10, 5), 10, None, 6, 10946)
    assert why and '施法失败' in why


def test_missing_snapshot_is_fail_open():
    """无 diag 快照（旧版 rcpt 只有 2 元素）→ 不早退，走原逻辑。"""
    assert da.reject_reason('x', ('m', 1), 11, '被打断', 5, 10946) is None
    assert da.reject_reason('x', None, 11, '被打断', 5, 10946) is None


def test_cd_rejection_flag():
    assert da.is_cd_rejection(da.classify_reject('法术还没有准备好。'))
    assert not da.is_cd_rejection(da.classify_reject('法力值不足'))
    assert not da.is_cd_rejection(da.classify_reject('被打断'))


def test_transient_rejection_flag():
    """瞬态（打断/移动/GCD）不该触发降频。"""
    assert da.is_transient_rejection(da.classify_reject('被打断'))
    assert da.is_transient_rejection(da.classify_reject('不能在移动中实施该动作'))
    assert da.is_transient_rejection(da.classify_reject('法术还没有准备好。'))
    assert not da.is_transient_rejection(da.classify_reject('法力值不足'))


# ══ 2026-12-09 CD 判断滞后修复（latency_audit 基线盲按 38.5%）══════════

def test_gcd_gate_covers_all_skills():
    """全技能 GCD 门：gcd_left>0 一律推迟（原门只盖星/填/灭 → 心爆盲按 50%）。"""
    for skill in (2944, 15286, 8092, da.STAR_PRESS_ID,
                  da.FILL_PRESS_ID, da.SWD_PRESS_ID):
        assert da.gcd_blocked(skill, 1), f'skill={skill} 应被 GCD 门拦下'
        assert da.gcd_blocked(skill, 2)
    # 放行情形：GCD 真结束 / 读不到（fail-open）/ 无技能
    assert not da.gcd_blocked(2944, 0)
    assert not da.gcd_blocked(8092, None)      # fail-open
    assert not da.gcd_blocked(None, 3)
    assert not da.gcd_blocked(2944, '1')       # 非整数读数 → 不可判 → 放行


def test_idle_gate_dynamic_ready_after_gcd():
    """GCD 真结束（PBGCD==0 → idle_gate=0.4s）→ nxt=0 仅 0.5s 即可按星辰。

    旧固定门 1.6s：填充门值中位 1.9s / max 5.5s（latency_audit C 段）。"""
    skill, why = da.decide(base_state(), dotsecs='172321', nxt=0,
                           nxt_zero_for=0.5, star_left=0, swd_left=10, mb_left=5,
                           idle_gate=0.4)
    assert skill == da.STAR_PRESS_ID, why
    skill, why = da.decide(base_state(), dotsecs='172321', nxt=0,
                           nxt_zero_for=0.5, star_left=5, swd_left=10, mb_left=5,
                           idle_gate=0.4)
    assert skill == da.FILL_PRESS_ID, why      # 星辰未就绪、灭在 CD → 填充
    skill, why = da.decide(base_state(), dotsecs='172300', nxt=0,
                           nxt_zero_for=0.5, star_left=0, swd_left=0, mb_left=5,
                           idle_gate=0.4)
    assert skill == da.SWD_PRESS_ID, why       # 灭就绪优先于星辰（v4 顺序）


def test_idle_gate_fallback_when_gcd_unreadable():
    """PBGCD 不可读（idle_gate=None）→ 回落 1.6s 固定门兜底，行为不变。"""
    skill, why = da.decide(base_state(), dotsecs='172300', nxt=0,
                           nxt_zero_for=0.5, star_left=0, idle_gate=None)
    assert skill is None, why
    skill, _ = da.decide(base_state(), dotsecs='172321', nxt=0,
                         nxt_zero_for=1.7, star_left=0, swd_left=10, mb_left=5,
                         idle_gate=None)
    assert skill == da.STAR_PRESS_ID


def test_press_gated_local_evidence():
    """本地证据闸：成功回执后 1.75s 全局不按；CD 类拒绝后 1.3s 该技能不重按。

    依据（latency_audit 修后首战实测定正）：战斗中 PBGCD 不可靠
    （CLEU 机密 → gcdUntil 停更 → 恒 0），本地事实是唯一可靠闸。"""
    floor = {15286: 100.0 + da.REJECT_RETRY_FLOOR}
    # 全局闸：成功回执后 1.0s（< 1.75）→ 任何技能都拦
    assert da.press_gated(2944, 101.0, {}, 100.0 + da.LOCAL_GCD_AFTER_OK)
    # 全局闸已过 → 放行
    assert not da.press_gated(2944, 102.0, {}, 100.0 + da.LOCAL_GCD_AFTER_OK)
    # 无任何证据 → 放行
    assert not da.press_gated(2944, 50.0, {}, 0.0)
    # 技能级闸：15286 被拒后 1.0s（< 1.3）→ 只拦 15286，不拦 2944
    assert da.press_gated(15286, 101.0, floor, 0.0)
    assert not da.press_gated(2944, 101.0, floor, 0.0)
    # 闸过期 → 放行
    assert not da.press_gated(15286, 102.0, floor, 0.0)


def test_mb_cd_floor_learned():
    """心爆个人 CD 闸：学习值夹逼 [3,8] + eps；不可读 → 先验 5.5。"""
    assert da.mb_cd_floor(100.0, 5.5) == 100.0 + 5.5 + da.MB_CD_EPS
    assert da.mb_cd_floor(100.0, None) == 100.0 + da.MB_CD_FALLBACK + da.MB_CD_EPS
    assert da.mb_cd_floor(100.0, 2.0) == 100.0 + 3.0 + da.MB_CD_EPS   # 下夹
    assert da.mb_cd_floor(100.0, 20.0) == 100.0 + 8.0 + da.MB_CD_EPS  # 上夹
    assert da.mb_cd_floor(100.0, 0) == 100.0 + da.MB_CD_FALLBACK + da.MB_CD_EPS


def test_gcd_evidence_ids_cover_dot_family():
    """GCD 证据类 = 无个人 CD 的 DoT 族 + 填充；心爆/星/灭有个人 CD 不在内。
    ★589 已移除（痛=手动，不进我方按压路径）。"""
    assert 589 not in da.REJECT_GCD_EVIDENCE_IDS
    assert 2944 in da.REJECT_GCD_EVIDENCE_IDS
    assert 15286 in da.REJECT_GCD_EVIDENCE_IDS
    assert da.FILL_PRESS_ID in da.REJECT_GCD_EVIDENCE_IDS
    assert 8092 not in da.REJECT_GCD_EVIDENCE_IDS
    assert da.STAR_PRESS_ID not in da.REJECT_GCD_EVIDENCE_IDS
    assert da.SWD_PRESS_ID not in da.REJECT_GCD_EVIDENCE_IDS


def test_single_instance_lock(tmp_path, monkeypatch):
    """★2026-12-10 双开互踩回归：同一把锁第二个实例必须拒绝，关闭后可再获取。"""
    monkeypatch.setattr(da, 'SINGLE_LOCK', str(tmp_path / 'dot_autopress.lock'))
    fd1 = da.acquire_single_instance()
    assert fd1 is not None
    assert da.acquire_single_instance() is None
    os.close(fd1)
    fd2 = da.acquire_single_instance()
    assert fd2 is not None
    os.close(fd2)


def test_infer_cd_left_prevents_repeated_bootstrap():
    """★真值补齐：CD 到期后 raw None，用最后真实导出+本地时钟推算，
    不能每周期把星辰当「未建账」再盲按。"""
    assert da.infer_cd_left(30, None, 0, 100) == 30.0
    assert da.infer_cd_left(None, 30, 100, 105) == 25.0
    assert da.infer_cd_left(None, 30, 100, 131) == 0.0
    assert da.infer_cd_left(None, None, 0, 131) is None


def test_mb_ready_preempts_star_and_filler():
    """★2026-12-10 用户实锤：nxt=0 且 PBMBCD=000（震爆就绪）→ 按 8，
    禁止星辰/鞭子插队；插件未点名由本地成品 CD 账补齐。"""
    skill, why = da.decide(base_state(), dotsecs='172321', nxt=0,
                           nxt_zero_for=5.0, star_left=0, swd_left=0, mb_left=0)
    assert skill == 8092, why
    assert '按 8' in why
    # 震爆在 CD → 星辰/灭/填充仍按原优先级；不可判(None) 保持旧回退。
    skill, _ = da.decide(base_state(), dotsecs='172321', nxt=0,
                         nxt_zero_for=5.0, star_left=0, swd_left=10, mb_left=5)
    assert skill == da.STAR_PRESS_ID
    # mb 不可判(None) 不能证明心爆在 CD → 星辰不插队（12-11 严格优先级）。
    skill, _ = da.decide(base_state(), dotsecs='172321', nxt=0,
                         nxt_zero_for=5.0, star_left=0, swd_left=10, mb_left=None)
    assert skill is None


def test_no_switch_hint_reports_local_ready_vs_plugin():
    """★2026-12-10 用户报「已冷却了还不切」的量化仪器：插件点名非 ready 技能，
    而本地账有缺/星灭就绪 → 报 [不切]；不改变按压，只供前后对比。"""
    hint = da.no_switch_hint('000000', 8092)
    assert hint and '[不切]' in hint and '8092' in hint
    hint = da.no_switch_hint('172321', 8092, star_left=0)
    assert hint and '星辰0s' in hint
    # 无 ready 证据 / nx=0 / 痛手动 / 账坏 → None
    assert da.no_switch_hint('172321', 8092) is None
    assert da.no_switch_hint('000000', 0) is None
    assert da.no_switch_hint('000000', 589) is None
    assert da.no_switch_hint(None, 8092) is None

def test_no_switch_hint_dot_selfmatch_exempt():
    """★2026-12-13 第四刀：点名 nx 即 DoT 段位本尊而该段位恰缺 → 不报（正常补挂）。"""
    assert da.no_switch_hint('000000', 2944) is None   # 瘟疫 seg1 缺 + 点名瘟疫
    assert da.no_switch_hint('000000', 15286) is None  # 拥抱 seg2 缺 + 点名拥抱
    # 反例：拥抱在账 trio[2]>0 且点名 15286 → 仍要报
    assert da.no_switch_hint('000021', 15286) is not None
    # 589 原豁免保留；其它缺段+点名 2944/15286 仍报
    assert da.no_switch_hint('000000', 589) is None
    assert da.no_switch_hint('001100', 2944) is not None
