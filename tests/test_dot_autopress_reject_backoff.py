"""2026-12-11 拒绝回写退避 + 合成 CD 回归测试。

实锤场景：插件 CD 读数（PBMBCD=000）与客户端「还没有准备好」拒绝矛盾，
固定 1.3s 重按底永不收敛（03:48：46 按 8 仅 1 次回执）。
修法：连续 CD 类拒绝 → 递进退避（2s 起步、翻倍、封顶 10s），
且把退避剩余作为「拒推定 CD」写回 decide，顶掉插件假就绪读数；
收到 [OK] 回执立即清零，退回插件真值。
"""
import sys, os
sys.path.insert(0, os.path.join(os.path.dirname(os.path.abspath(__file__)), '..', 'tools'))
import dot_autopress as da


def test_reject_backoff_progressive_and_capped():
    """连续 CD 类拒绝：2s 起步、逐次翻倍、封顶 10s；30s 空窗重新计次。"""
    streak, last = {}, {}
    seq = []
    now = 100.0
    for _ in range(5):
        now += 1.0
        n, w = da.next_reject_backoff(streak, last, 8092, now)
        seq.append((n, w))
    assert seq[0] == (1, 2.0)
    assert seq[1] == (2, 4.0)
    assert seq[2] == (3, 8.0)
    assert seq[3] == (4, 10.0)
    assert seq[4] == (5, 10.0)
    # 30s 空窗 → 重新计次（不跨 GCD/场次累计）
    n, w = da.next_reject_backoff(streak, last, 8092, now + 31.0)
    assert n == 1 and w == 2.0


def test_synth_cd_overrides_plugin_ready():
    """合成 CD 顶掉插件 000：心爆被客户端拒但 PBMBCD=000 时，mb_eff=3 → 不假就绪
    （心爆分支不触发），填充按合成 CD 正确放行。"""
    st = {'wall_ts': 100.0, 'src': 'BPState', 'fresh': True, 'dead': False,
          'combat': True, 'has_target': True, 'frd': '0'}
    # mb_synth=3 → mb_eff=3 ≠ 0 → 心爆不触发；全冷却+fill 条件满足 → 鞭笞
    skill, why = da.decide(st, dotsecs='172321', nxt=0, now=100.0,
                           nxt_zero_for=0.1, star_left=20, swd_left=10,
                           mb_left=0, mb_synth=3.0, idle_gate=0.4)
    assert skill == da.FILL_PRESS_ID, why
    assert '3s' in why
    # DoT 未全在账 → 不填，返回 None（心爆被合成 CD 挡住，但填充条件不满足）
    skill, _ = da.decide(st, dotsecs='002321', nxt=0, now=100.0,
                         nxt_zero_for=5.0, star_left=20, swd_left=10,
                         mb_left=0, mb_synth=3.0, idle_gate=0.4)
    assert skill is None


def test_synth_cd_does_not_block_star_when_no_reject():
    """无合成 CD（未被拒）时，插件真值照常参与判定。"""
    st = {'wall_ts': 100.0, 'src': 'BPState', 'fresh': True, 'dead': False,
          'combat': True, 'has_target': True, 'frd': '0'}
    skill, _ = da.decide(st, dotsecs='172321', nxt=0, now=100.0,
                         nxt_zero_for=5.0, star_left=0, swd_left=10,
                         mb_left=5)
    assert skill == da.STAR_PRESS_ID


def test_clear_reject_backoff_on_ok():
    """[OK] 回执后拒绝退避清零，退回插件真值。"""
    streak, backoff = {8092: 3}, {8092: 105.0}
    da.clear_reject_backoff(streak, backoff, 8092)
    assert streak == {} and backoff == {}
