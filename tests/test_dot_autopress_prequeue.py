"""GCD 尾巴预按（prequeue）回归测试。

用户定案（2026-12-11）：GCD 结束前就应按键，把翻页/按键延迟藏进 GCD。
但本服没有零售式法术队列证据，预按必须是「同一 GCD 一次、被拒钉回到期点」，
不能把个人 CD 当 GCD 尾巴提前放行。
"""
import sys, os
sys.path.insert(0, os.path.join(os.path.dirname(os.path.abspath(__file__)), '..', 'tools'))
import dot_autopress as da
import time


def base_state(**kw):
    st = {
        'wall_ts': time.time(),
        'src': 'BPState',
        'fresh': True,
        'dead': False,
        'combat': True,
        'has_target': True,
        'frd': '0',
    }
    st.update(kw)
    return st


def test_prequeue_open_only_in_tail_and_once_per_gcd():
    due = 100.0
    assert not da.prequeue_open(99.0, due, 0.0)          # 距到期 1s，太早
    assert da.prequeue_open(99.75, due, 0.0)             # 尾巴 0.25s，开窗
    assert da.prequeue_open(99.95, due, 0.0)
    assert not da.prequeue_open(99.75, due, due)         # 本 GCD 已预按过
    assert not da.prequeue_open(100.1, due, 0.0)         # 已到期，走正常路径


def test_press_gated_blocks_until_tail_when_prequeue_disabled():
    due = 100.0 + da.LOCAL_GCD_AFTER_OK
    assert da.press_gated(2944, 101.5, {}, due)          # 非预按模式，尾巴也拦
    assert not da.press_gated(2944, 102.0, {}, due)      # 到期放行


def test_press_gated_prequeue_opens_tail_but_not_cd_floor():
    due = 100.0 + da.LOCAL_GCD_AFTER_OK
    # 预按开窗：尾巴内放行一次
    assert not da.press_gated(2944, 101.5, {}, due,
                             allow_prequeue=True)
    # 个人 CD 闸永远先于预按窗（心爆 pts+5.9 场景）
    floor = {8092: 100.0 + 5.9}
    assert da.press_gated(8092, 101.5, floor, due,
                          allow_prequeue=True)
    assert da.press_gated(8092, 105.0, floor, due,
                          allow_prequeue=True)


def test_prequeue_eligibility():
    # DoT：无个人 CD，恒可预按；鞭笞不预按，严格等 GCD 到期后按（12-11 定案）
    assert da.prequeue_eligible(2944)
    assert da.prequeue_eligible(15286)
    assert not da.prequeue_eligible(da.FILL_PRESS_ID)
    # 心爆/星辰/灭：仅个人 CD 归零可预按
    assert da.prequeue_eligible(8092, mb_left=0)
    assert not da.prequeue_eligible(8092, mb_left=2)
    assert da.prequeue_eligible(da.STAR_PRESS_ID, star_left=0)
    assert not da.prequeue_eligible(da.STAR_PRESS_ID, star_left=2)
    assert da.prequeue_eligible(da.SWD_PRESS_ID, swd_left=0)
    assert not da.prequeue_eligible(da.SWD_PRESS_ID, swd_left=2)
    # 其它（含已移除的痛）不预按
    assert not da.prequeue_eligible(589)


def test_filler_strict_priority_and_fast_switch():
    """12-11 用户定案：鞭笞必须在心爆/星辰/灭全冷却 + 瘟拥在账才填；
    且全冷却时不吃 nxt_zero 持续门，到期后立即发（DoT>0.5s 守卫）。"""
    # 心爆在 CD、灭/星辰在 CD、痛/瘟/拥在账 → nxt=0 即可决策按 0（不吃 idle_gate）
    skill, why = da.decide(base_state(), dotsecs='172321', nxt=0,
                           nxt_zero_for=0.1, star_left=20, swd_left=10,
                           mb_left=3, idle_gate=0.4)
    assert skill == da.FILL_PRESS_ID, why
    assert '全冷却' in why and '按 0' in why
    # 心爆仅剩 1s：鞭笞免门会让心爆到点撞 GCD → 不得填，回落 0.4s 门
    skill, _ = da.decide(base_state(), dotsecs='172321', nxt=0,
                         nxt_zero_for=0.1, star_left=20, swd_left=10,
                         mb_left=1, idle_gate=0.4)
    assert skill is None
    # DoT 剩余 1s（近窗）且 nxt 门未到 → 不立即填，走 0.4s 门防抢刷新点名
    skill, _ = da.decide(base_state(), dotsecs='172301', nxt=0,
                         nxt_zero_for=0.1, star_left=20, swd_left=10,
                         mb_left=3, idle_gate=0.4)
    assert skill is None
    # 拥抱账已过期（00）→ 不是「都在冷却」的填充语境，等插件点名/到期处理
    skill, _ = da.decide(base_state(), dotsecs='172300', nxt=0,
                         nxt_zero_for=0.1, star_left=20, swd_left=10,
                         mb_left=3, idle_gate=0.4)
    assert skill is None
    # 星辰未冷却 → 不填
    skill, _ = da.decide(base_state(), dotsecs='172321', nxt=0,
                         nxt_zero_for=5.0, star_left=0, swd_left=10,
                         mb_left=3, idle_gate=0.4)
    assert skill == da.STAR_PRESS_ID


def test_star_requires_mb_swd_and_dots_on_cd():
    """12-11 用户定案：心爆/拥抱/瘟疫/灭全不可用才打星辰。
    未建账(None)不能当作「已冷却」，灭未建账时先灭建账。"""
    # 心爆在 CD + 瘟拥在账 + 灭在 CD → 星辰就绪可打
    skill, why = da.decide(base_state(), dotsecs='172321', nxt=0,
                           nxt_zero_for=5.0, star_left=0, swd_left=10, mb_left=5)
    assert skill == da.STAR_PRESS_ID, why
    assert '全不可用' in why or '心爆5s/灭10s' in why
    # 拥抱不在账 → 即使灭/心爆在 CD 也不打星辰
    skill, _ = da.decide(base_state(), dotsecs='170021', nxt=0,
                         nxt_zero_for=5.0, star_left=0, swd_left=10, mb_left=5)
    assert skill is None
    # 灭真就绪（000）→ 灭优先（★2026-12-12 READY_MAX 2→0：剩 1s 提前按会被服务器拒）
    skill, _ = da.decide(base_state(), dotsecs='172321', nxt=0,
                         nxt_zero_for=5.0, star_left=0, swd_left=0, mb_left=5)
    assert skill == da.SWD_PRESS_ID
    # 灭剩 1s（未真就绪）→ 不按灭（等真就绪），按星辰（全冷却语义以真值为准）
    skill, why = da.decide(base_state(), dotsecs='172321', nxt=0,
                           nxt_zero_for=5.0, star_left=0, swd_left=1, mb_left=5)
    assert skill == da.STAR_PRESS_ID, why


def test_sensor_degrade_unblocks_after_60s():
    """CD 值连续 None >60s = 传感器不可用 → 降级放行，但日志不谎称 CD。"""
    skill, why = da.decide(base_state(), dotsecs='172321', nxt=0,
                           nxt_zero_for=0.1, star_left=20,
                           swd_left=None, mb_left=None, idle_gate=0.4,
                           mb_sensor_failed=True, swd_sensor_failed=True)
    assert skill == da.FILL_PRESS_ID, why
    assert '传感器降级' in why
    # 正常路径：未建账仍不许填充（防坏信号永久锁死而非放松优先级）
    skill, _ = da.decide(base_state(), dotsecs='172321', nxt=0,
                         nxt_zero_for=0.1, star_left=20,
                         swd_left=None, mb_left=None, idle_gate=0.4)
    assert skill is None


    # 星辰传感器也坏时同机制降级，填充不再被单个坏信号锁死
    skill, why = da.decide(base_state(), dotsecs='172321', nxt=0,
                           nxt_zero_for=0.1, star_left=None,
                           swd_left=None, mb_left=None, idle_gate=0.4,
                           mb_sensor_failed=True, swd_sensor_failed=True,
                           star_sensor_failed=True)
    assert skill == da.FILL_PRESS_ID, why
    assert 'star=True' in why


def test_filler_gcd_retry_is_short_not_1_3s():
    """鞭笞撞 GCD 的重试节拍必须 <0.3s，不吃通用 1.3s 拒绝底。"""
    assert da.FILL_GCD_RETRY <= 0.3


def test_prequeue_reject_floor_pins_to_due_not_plus_penalty():
    assert da.prequeue_reject_floor(100.0, 99.75) == 100.0
    assert da.prequeue_reject_floor(100.0, 100.1) == 100.1  # 已过期 → 立即到期
    assert da.prequeue_reject_floor(None, 99.75) == 99.75


def test_prequeue_pin_excludes_channel_busy():
    info = {'preq': True, 'gcd_due': 100.0}
    assert da.prequeue_pin_applies(info, da.classify_reject('法术还没有准备好。'))
    assert not da.prequeue_pin_applies(
        info, da.classify_reject('另外一个动作正在进行中'))
    assert not da.prequeue_pin_applies(None, '冷却未到')
