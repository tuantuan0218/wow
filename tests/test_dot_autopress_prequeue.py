"""GCD 尾巴预按（prequeue）回归测试。

用户定案（2026-12-11）：GCD 结束前就应按键，把翻页/按键延迟藏进 GCD。
但本服没有零售式法术队列证据，预按必须是「同一 GCD 一次、被拒钉回到期点」，
不能把个人 CD 当 GCD 尾巴提前放行。
"""
import sys, os
sys.path.insert(0, os.path.join(os.path.dirname(os.path.abspath(__file__)), '..', 'tools'))
import dot_autopress as da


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
    # DoT/填充：无个人 CD，恒可预按
    assert da.prequeue_eligible(2944)
    assert da.prequeue_eligible(15286)
    assert da.prequeue_eligible(da.FILL_PRESS_ID)
    # 心爆/星辰/灭：仅个人 CD 归零可预按
    assert da.prequeue_eligible(8092, mb_left=0)
    assert not da.prequeue_eligible(8092, mb_left=2)
    assert da.prequeue_eligible(da.STAR_PRESS_ID, star_left=0)
    assert not da.prequeue_eligible(da.STAR_PRESS_ID, star_left=2)
    assert da.prequeue_eligible(da.SWD_PRESS_ID, swd_left=0)
    assert not da.prequeue_eligible(da.SWD_PRESS_ID, swd_left=2)
    # 其它（含已移除的痛）不预按
    assert not da.prequeue_eligible(589)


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
