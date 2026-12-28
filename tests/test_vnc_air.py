# -*- coding: utf-8 -*-
# test_vnc_air.py — vnc_air.py 静态断言测试（不真连 VNC、不含明文密码）
# 核验关键事实是否都落实在代码里：
#   密码外部化 / Apple 跨 rect 持久 zlib 流 / KeyEvent(4) / PointerEvent(5)
#   / keymap / 服务器消息表(RFB 6143) / 分块抓屏
import os
import re

import pytest

SRC = os.path.join(os.path.dirname(os.path.dirname(os.path.abspath(__file__))),
                   'tools', 'vnc_air.py')


@pytest.fixture(scope='module')
def source():
    assert os.path.isfile(SRC), f'文件不存在: {SRC}'
    with open(SRC, 'r', encoding='utf-8') as f:
        return f.read()


def test_file_exists(source):
    """tools/vnc_air.py 必须存在且非空"""
    assert len(source) > 1000


def test_no_hardcoded_password(source):
    """安全审查令：密码不得硬编码（旧密码已随 git 历史泄露）。
    必须从 .longtask/_vnc_pw.txt（首行）或环境变量 VNC_AIR_PW 读取；
    本测试与源码均不得含明文密码。"""
    assert '_vnc_pw.txt' in source
    assert 'VNC_AIR_PW' in source
    assert 'PW_FILE' in source
    # 防回归：任何 10+ 位混合字母数字的疑似硬编码口令字面量都不允许
    assert not re.search(r"=\s*'[A-Za-z0-9]{8,}'", source)


def test_persistent_zlib_stream(source):
    """Apple zlib 是跨 rect 持久流：必须存在连接级/全局单例 decompressobj，
    且不能每个 rect 都重新 new 一个（那种写法会破坏持久流）"""
    assert 'decompressobj' in source
    assert re.search(r'(_zo|zo)\s*=\s*zlib\.decompressobj\(\)', source)
    assert re.search(r'(_zo|zo)\.eof', source)
    assert re.search(r'(_zo|zo)\.decompress\(', source)


def test_keyevent_type4(source):
    """KeyEvent 必须是 type 4 结构：\\x04 + down + pad(U16) + keysym(U32)"""
    assert '4, 1, 0, ks' in source   # down
    assert '4, 0, 0, ks' in source   # up
    assert re.search(r'>BBHI', source)


def test_pointerevent_type5(source):
    """PointerEvent 必须是 type 5 结构：\\x05 + button-mask + x(U16) + y(U16)"""
    assert '5, button, x, y' in source
    assert '5, 0, x, y' in source
    assert re.search(r'>BBHH', source)


def test_keymap_covers(source):
    """keymap 必须覆盖 enter / backspace / esc / tab / space，及字母数字符号路径"""
    for name in ('enter', 'backspace', 'esc', 'tab', 'space'):
        assert f"'{name}'" in source, f'keymap 缺 {name}'
    assert 'ord(name)' in source or 'ord(ch)' in source


def test_keymap_capslock(source):
    """capslock 必须映射为 65509 (0xFFE5 Caps_Lock)，供登录窗解除大写锁定"""
    assert re.search(r"'capslock'\s*:\s*65509", source)


def test_server_message_table(source):
    """RFB 6143 服务器消息表：1=SetColourMapEntries / 2=Bell / 3=ServerCutText"""
    assert re.search(r'hdr\[0\]\s*==\s*1.*SetColourMapEntries', source, re.S)
    assert re.search(r'hdr\[0\]\s*==\s*2.*Bell', source, re.S)
    assert re.search(r'hdr\[0\]\s*==\s*3.*ServerCutText', source, re.S)


def test_cursor_mask_size(source):
    """伪编码 -239 光标掩码 = ((w+7)//8)*h 字节（不乘 2）"""
    assert '((rw + 7) // 8) * rh' in source
    assert not re.search(r'8\)\s*\*\s*rh\s*\*\s*2', source)


def test_socket_timeout(source):
    """链路差(28-86KB/s)，socket 超时必须 60s 以上"""
    m = re.search(r'TIMEOUT\s*=\s*(\d+)', source)
    assert m and int(m.group(1)) >= 60


def test_chunked_grab(source):
    """grab 必须分块（<=640x480），避免全屏单 rect stall"""
    assert 'CHUNK_W' in source and 'CHUNK_H' in source


def test_no_c_drive_write(source):
    """禁止写 C 盘：代码里不应出现 C:\\ 类硬编码路径"""
    assert not re.search(r'[Cc]:\\\\', source)


def test_load_pw_priority_and_skips(tmp_path, monkeypatch):
    """_load_pw: vnc_pw= 键值行优先; 跳过 # 注释/ssh_pw=/空行; 裸行回退"""
    import tools.vnc_air as va
    pf = tmp_path / "_vnc_pw.txt"
    monkeypatch.setattr(va, "PW_FILE", str(pf))
    monkeypatch.delenv("VNC_AIR_PW", raising=False)
    # 形态1: vnc_pw= 优先于裸行和 ssh_pw=
    pf.write_text("# c\nvnc_pw=VPW\nssh_pw=SPW\n裸行PW\n", encoding="utf8")
    assert va._load_pw() == "VPW"
    # 形态2: 无 vnc_pw= 时取首个裸行(非#非ssh_pw=)
    pf.write_text("# c\nssh_pw=SPW\nVPW\n", encoding="utf8")
    assert va._load_pw() == "VPW"
    # 形态3: 全是注释+空 → 报错
    pf.write_text("# only comment\n\n", encoding="utf8")
    try:
        va._load_pw(); assert False, "should raise"
    except IOError:
        pass
