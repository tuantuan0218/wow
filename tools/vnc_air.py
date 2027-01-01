#!/usr/bin/env python3
# vnc_air.py — 艾尔(Mac，IP 已从 192.168.1.12 漂移到 192.168.1.5，2026-12-28 核查) 的"眼+手"通道工具
# 自包含：裸 RFB 3.8 握手 + VNC auth(密码 （见 .longtask/_vnc_pw.txt）) + 抓小区域/按键/点击
# 依赖：仅 pycryptodome(DES) + pillow（本机已装），零新增外部依赖
# 注意：抓取区域必须小(<1000x800)，全屏 raw 传输会 stall 卡死（历史教训）
import socket, struct, sys, os, time, zlib, argparse


def type_from_pwfile():
    """从 .longtask/_vnc_pw.txt 读 ssh_pw= 行的值（不进命令行/历史）"""
    with open(PW_FILE, 'r', encoding='utf-8') as f:
        for l in f:
            l = l.strip()
            if l.startswith('ssh_pw='):
                return l.split('=', 1)[1]
    raise IOError(f'[vnc_air] {PW_FILE} 中无 ssh_pw= 行')

HOST = os.environ.get('AIR_HOST', '192.168.1.5')  # 艾尔 IP 会漂移：用 AIR_HOST 覆盖
PORT = 5900
TIMEOUT = 60               # socket 超时（秒）：局域网但链路差(28-86KB/s)，必须 60s+

# 密码不硬编码（旧密码已随 git 历史泄露，安全审查令）：
# 从 .longtask/_vnc_pw.txt（首行）或环境变量 VNC_AIR_PW 读取；
# _vnc_pw.txt 已在 .gitignore，永不入库。
PW_FILE = os.path.join(os.path.dirname(os.path.dirname(os.path.abspath(__file__))),
                       '.longtask', '_vnc_pw.txt')


def _load_pw():
    """读 VNC 密码：环境变量 VNC_AIR_PW 优先，其次 .longtask/_vnc_pw.txt（vnc_pw= 键值行优先，跳过 #/ssh_pw=/空行，裸行回退）"""
    pw = os.environ.get('VNC_AIR_PW', '').strip()
    if pw:
        return pw
    with open(PW_FILE, 'r', encoding='utf-8') as f:
        lines = [l.strip().replace('\r', '') for l in f]
    kv = {l.split('=',1)[0]: l.split('=',1)[1] for l in lines
          if '=' in l and not l.startswith('#')}
    pw = kv.get('vnc_pw') or next((l for l in lines
          if l and not l.startswith('#') and not l.startswith('ssh_pw=')
          and '=' not in l), '')
    if not pw:
        raise IOError(f'[vnc_air] 密码为空：请写入 {PW_FILE} 首行或设 VNC_AIR_PW')
    return pw


# ---------- 基础工具 ----------

def _vnc_des_key(pw):
    """VNC auth 密码 -> 8 字节 DES 密钥（每字节位序反转）"""
    pw = (pw + '\0' * 8)[:8].encode('latin1')
    k = bytearray(8)
    for i in range(8):
        r = 0
        for j in range(8):
            if pw[i] & (1 << j):
                r |= 1 << (7 - j)
        k[i] = r
    return bytes(k)


def _rd(sock, n, what='data'):
    """读满 n 字节；读不满就报错并打印已读字节数"""
    d = b''
    while len(d) < n:
        try:
            c = sock.recv(n - len(d))
        except socket.timeout:
            raise IOError(f'[vnc_air] 读 {what} 超时: 已读 {len(d)}/{n} 字节')
        if not c:
            raise IOError(f'[vnc_air] 连接关闭: 读 {what} 只得到 {len(d)}/{n} 字节')
        d += c
    return d


# ---------- 键码映射 ----------

KEYMAP = {
    'enter': 0xFF0D, 'return': 0xFF0D,
    'backspace': 0xFF08, 'esc': 0xFF1B, 'escape': 0xFF1B,
    'tab': 0xFF09, 'space': 0x20, 'up': 0xFF52, 'down': 0xFF54,
    'left': 0xFF51, 'right': 0xFF53, 'delete': 0xFFFF, 'home': 0xFF50,
    'end': 0xFF57, 'pageup': 0xFF55, 'pagedown': 0xFF56,
    'f14': 0x1008ff0c, 'f15': 0x1008ff0d,
    'capslock': 65509,  # 0xFFE5 Caps_Lock (RFB keysym)，登录窗解锁攻坚用
}


def keysym_for(name):
    """把键名映射为 X11 keysym；ASCII 字符直接用码点"""
    if name in KEYMAP:
        return KEYMAP[name]
    if len(name) == 1:
        o = ord(name)
        if o < 256:  # macOS 上 ASCII/latin1 字符 keysym = 码点
            return o
    raise ValueError(f'[vnc_air] 不认识的键名: {name!r}')


# ---------- 连接 ----------

def connect(timeout=TIMEOUT):
    """裸 RFB 3.8 握手 + VNC auth + ClientInit(shared=1)。
    返回 (socket, w, h)。已发送 SetPixelFormat(小端 BGRA)。"""
    from Crypto.Cipher import DES
    sock = socket.create_connection((HOST, PORT), timeout=timeout)
    sock.settimeout(timeout)
    print(f'[vnc_air] 连上 {HOST}:{PORT}', flush=True)

    banner = _rd(sock, 12, 'banner')
    print(f'[vnc_air] server banner: {banner!r}', flush=True)
    sock.sendall(b'RFB 003.008\n')

    # 安全类型列表
    n = _rd(sock, 1, 'sec-type-count')[0]
    types = _rd(sock, n, 'sec-types')
    print(f'[vnc_air] 安全类型: {list(types)}', flush=True)
    if 2 not in types:
        raise IOError(f'[vnc_air] 服务器不支持 VNC auth(2)，只有 {list(types)}')
    sock.sendall(b'\x02')

    # VNC auth: 16 字节挑战，DES 加密回传
    chal = _rd(sock, 16, 'challenge')
    c = DES.new(_vnc_des_key(_load_pw()), DES.MODE_ECB)
    sock.sendall(c.encrypt(chal))
    sec = struct.unpack('>I', _rd(sock, 4, 'security-result'))[0]
    if sec != 0:
        raise IOError(f'[vnc_air] VNC auth 失败: security-result={sec}')
    print('[vnc_air] 认证 PASS', flush=True)

    # ClientInit: shared=1
    sock.sendall(b'\x01')

    # ServerInit: w,h + pixel format(16) + name
    si = _rd(sock, 24, 'server-init')
    w, h = struct.unpack('>HH', si[:4])
    nlen = struct.unpack('>I', si[20:24])[0]
    name = _rd(sock, nlen, 'server-name') if nlen else b''
    print(f'[vnc_air] ServerInit: {w}x{h} 名字={name.decode("utf-8", "replace")!r}', flush=True)

    # 持久 zlib 流（全局单例）：Apple 的 zlib 是跨 rect 持久流，
    # 整个连接只能用一个 decompressobj()，仅在 .eof 时重建；
    # 每段解压用 zo.decompress(raw)，不能用 zlib.decompress()（Apple 流无收尾标记会报 -5）
    global _zo
    _zo = zlib.decompressobj()

    # 不发 SetPixelFormat！用服务器默认格式（实测配方，源自 _vnc_check2.py 04:27 出画）。
    # 客户端自造的 SetPixelFormat 会让 Apple 服务端直接断连（19:48/19:50 两次实证）。
    return sock, w, h


def set_encodings(sock, encs):
    """SetEncodings（负数为 pseudo-encoding，需带符号）"""
    payload = b''.join(struct.pack('>i', e) for e in encs)
    sock.sendall(struct.pack('>BxH', 2, len(encs)) + payload)


# ---------- 抓帧 ----------

# 持久 zlib 解压对象（连接建立时在 connect() 中初始化，跨 rect 复用）
_zo = None
CHUNK_W, CHUNK_H = 640, 480   # 默认分块上限：zlib 分块 720x450 快且稳，640x480 以内更保险


def _zlib_inflate(comp, need):
    """用持久 decompressobj 解一段 Apple zlib 数据，返回像素字节。
    流不结束就继续复用 _zo；若 .eof（流收尾）则重建一个新的。"""
    global _zo
    data = _zo.decompress(comp)
    if _zo.eof:
        _zo = zlib.decompressobj()
    return data


def grab(sock, x, y, w, h, out_png=None, screen_size=None):
    """抓取区域 (x,y,w,h)，返回 (PIL RGBA Image, 实际画布w, 实际画布h)。
    自动按 640x480 分块请求（全屏单 rect raw 会 stall：服务端慢速喂流）。
    只请求 zlib(6) 编码就基本不会收到伪编码。
    screen_size=(sw,sh)：提供时越界部分会被钳制到屏幕边界
    （越界 rect 会让 Apple 服务端静默 stall：实证 grab(1420,1580,400,240)
    y+h=1820>1800 三连超时，而 y+h=1800 的请求全部成功）。"""
    from PIL import Image
    set_encodings(sock, [6])  # 只请求 zlib：服务器默认格式下实测出画

    # 分块：每块不超过 640x480；先钳制到屏幕边界（越界 rect 会让 Apple 服务端静默 stall：
    # 实证 grab(1420,1580,400,240) y+h=1820>1800 三连超时，而 y+h=1800 的请求全部成功）
    if screen_size:
        sw, sh = screen_size
        w = min(w, sw - x)
        h = min(h, sh - y)
    chunks = []
    cy = y
    while cy < y + h:
        cx = x
        ch_h = min(CHUNK_H, y + h - cy)
        while cx < x + w:
            ch_w = min(CHUNK_W, x + w - cx)
            chunks.append((cx, cy, ch_w, ch_h))
            cx += ch_w
        cy += ch_h
    print(f'[vnc_air] 请求区域 ({x},{y}) {w}x{h}，分 {len(chunks)} 块(<= {CHUNK_W}x{CHUNK_H})', flush=True)

    frames = []  # (rx, ry, rw, rh, bytes)
    for (cx, cy, cw2, ch2) in chunks:
        sock.sendall(struct.pack('>BBHHHH', 3, 0, cx, cy, cw2, ch2))  # FBU 非增量
        got = 0
        deadline = time.time() + TIMEOUT
        while got < cw2 * ch2:
            if time.time() > deadline:
                raise IOError('[vnc_air] 等待 FramebufferUpdate 超时')
            hdr = _rd(sock, 4, 'fbu-header')
            if hdr[0] != 0:
                # 服务器→客户端消息表（RFB 6143）：
                #   0=FramebufferUpdate 1=SetColourMapEntries(负载 5+6n 字节)
                #   2=Bell(无负载)  3=ServerCutText(3 pad + U32 长度 + 文本)
                if hdr[0] == 1:      # SetColourMapEntries: 5 字节头 + n 个颜色(每个 6 字节)
                    h5 = _rd(sock, 5, 'cmap-hdr')
                    ncol = struct.unpack('>H', h5[3:5])[0]
                    _rd(sock, ncol * 6, 'cmap-colours')
                    continue
                if hdr[0] == 2:      # Bell: 无负载
                    continue
                if hdr[0] == 3:      # ServerCutText: 3 pad + U32 长度 + 文本
                    _rd(sock, 3, 'cut-pad')
                    ln = struct.unpack('>I', _rd(sock, 4, 'cut-len'))[0]
                    _rd(sock, ln, 'cut-text')
                    continue
                raise IOError(f'[vnc_air] 非预期服务器消息 type={hdr[0]}')
            nrect = struct.unpack('>H', hdr[2:4])[0]
            print(f'[vnc_air] FBU: {nrect} 个 rect', flush=True)
            for _ in range(nrect):
                rhdr = _rd(sock, 12, 'rect-header')
                rx, ry, rw, rh = struct.unpack('>HHHH', rhdr[:8])
                enc = struct.unpack('>i', rhdr[8:12])[0]
                print(f'[vnc_air]   rect ({rx},{ry}) {rw}x{rh} enc={enc}', flush=True)
                if enc == 6:         # zlib 编码：4字节大端压缩长度 + zlib 数据(BGRX)
                    ln = struct.unpack('>I', _rd(sock, 4, 'zlib-len'))[0]
                    comp = _rd(sock, ln, 'zlib-data')
                    data = _zlib_inflate(comp, rw * rh * 4)
                    need = rw * rh * 4
                    if len(data) < need:
                        data = data.ljust(need, b'\x00')  # 偶有缺尾，补齐防炸
                    frames.append((rx, ry, rw, rh, data))
                    # Apple 常回传比请求更大的对齐瓦片：只要该 rect 完整覆盖本块请求区即算完成
                    # （旧判定 (rx,ry)==(cx,cy) 对非 (0,0) 请求会永不满足 → 90s 必超时）
                    if rx <= cx and ry <= cy and rx + rw >= cx + cw2 and ry + rh >= cy + ch2:
                        got += cw2 * ch2
                elif enc == 0:       # raw 编码（BGRX）
                    frames.append((rx, ry, rw, rh, _rd(sock, rw * rh * 4, 'raw-data')))
                    if rx <= cx and ry <= cy and rx + rw >= cx + cw2 and ry + rh >= cy + ch2:
                        got += cw2 * ch2
                elif enc == -239:    # Cursor pseudo: 光标像素 + 掩码 ((w+7)//8)*h 字节
                    _rd(sock, rw * rh * 4, 'cursor-pix')
                    _rd(sock, ((rw + 7) // 8) * rh, 'cursor-mask')
                    continue
                elif enc < 0:        # 其他负数伪编码：当无负载跳过
                    print(f'[vnc_air]   跳过伪编码 enc={enc}（按无负载处理）', flush=True)
                    continue
                else:
                    raise IOError(f'[vnc_air] 未处理的编码 enc={enc}')

    # Apple 可能回传比请求更大的瓦片区域，取 rect 并集画布再裁剪
    minx = min(f[0] for f in frames); miny = min(f[1] for f in frames)
    cw = max(f[0] + f[2] for f in frames) - minx
    ch = max(f[1] + f[3] for f in frames) - miny
    px = bytearray(cw * ch * 4)
    for (rx, ry, rw, rh, data) in frames:
        for row in range(rh):
            off = ((ry - miny + row) * cw + (rx - minx)) * 4
            px[off:off + rw * 4] = data[row * rw * 4:(row + 1) * rw * 4]
    im = Image.frombytes('RGBA', (cw, ch), bytes(px), 'raw', 'BGRA')
    # 裁剪到请求区域（若并集画布覆盖了它）
    cx0, cy0 = x - minx, y - miny
    if cx0 >= 0 and cy0 >= 0 and cx0 + w <= cw and cy0 + h <= ch:
        im = im.crop((cx0, cy0, cx0 + w, cy0 + h))
    return im, im.width, im.height


def grab_png(sock, x, y, w, h, out_png, screen_size=None):
    """抓帧并存 PNG，返回 (out_png, 图宽, 图高)"""
    im, gw, gh = grab(sock, x, y, w, h, out_png, screen_size=screen_size)
    im.save(out_png)
    print(f'[vnc_air] 已保存 {out_png} ({gw}x{gh})', flush=True)
    return out_png, gw, gh


# ---------- 手（输入注入） ----------

def key(sock, name, delay=0.05):
    """发一次按键（down+up）。name 可为 'enter'/'esc'/单字符等。"""
    ks = keysym_for(name)
    # KeyEvent = type(4) + down-flag + pad(U16) + keysym(U32)
    sock.sendall(struct.pack('>BBHI', 4, 1, 0, ks))
    time.sleep(delay)
    sock.sendall(struct.pack('>BBHI', 4, 0, 0, ks))
    print(f'[vnc_air] key {name!r} (keysym=0x{ks:X}) 已发送', flush=True)


def click(sock, x, y, button=1):
    """PointerEvent 点击：按下+抬起。button: 1=左 2=中 3=右"""
    # PointerEvent = type(5) + mask + x(U16) + y(U16)
    sock.sendall(struct.pack('>BBHH', 5, button, x, y))
    time.sleep(0.06)
    sock.sendall(struct.pack('>BBHH', 5, 0, x, y))
    print(f'[vnc_air] click ({x},{y}) button={button} 已发送', flush=True)


def type_text(sock, s):
    """逐字符发键。macOS 上 ASCII 字符 keysym = latin1 码点"""
    for ch in s:
        key(sock, ch, delay=0.04)
        time.sleep(0.06)
    print(f'[vnc_air] type {s!r} 完成', flush=True)


# ---------- CLI ----------

def main():
    ap = argparse.ArgumentParser(description='艾尔 VNC 眼+手通道')
    ap.add_argument('action', choices=['grab', 'key', 'click', 'type'])
    ap.add_argument('args', nargs='*', help='grab: x y w h out.png / key: 键名 / click: x y / type: 文本')
    a = ap.parse_args()
    sock, sw, sh = connect()
    try:
        if a.action == 'grab':
            if len(a.args) < 5:
                ap.error('grab 需要: x y w h out.png')
            x, y, w, h = map(int, a.args[:4])
            grab_png(sock, x, y, w, h, a.args[4], screen_size=(sw, sh))
        elif a.action == 'key':
            if not a.args:
                ap.error('key 需要: 键名')
            key(sock, a.args[0])
        elif a.action == 'click':
            if len(a.args) < 2:
                ap.error('click 需要: x y')
            click(sock, int(a.args[0]), int(a.args[1]))
        elif a.action == 'type':
            if not a.args:
                ap.error('type 需要: 文本')
            type_text(sock, a.args[0])
    finally:
        sock.close()
    print(f'[vnc_air] 完成 屏幕={sw}x{sh}', flush=True)


if __name__ == '__main__':
    main()
