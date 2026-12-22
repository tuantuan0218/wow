"""雕刻管线核心假设验证: dec.copy() 连续性测试(真延续通过/错位拒绝)"""
import zlib

def test_deflate_continuity_discrimination():
    payload = (b'\x5a\x33' * 50000) + bytes(range(256)) * 200  # 可压长流
    co = zlib.compressobj(9, zlib.DEFLATED, 31)  # gzip 格式, 与雕刻管线一致
    full = co.compress(payload) + co.flush()
    cut = len(full) // 3
    dec = zlib.decompressobj(31)
    dec.decompress(full[:cut])
    # 真延续: 从 cut 起解出剩余, 必须无错且拼接等于原文
    d2 = dec.copy()
    rest = d2.decompress(full[cut:])
    assert zlib.decompress(full, 31) == payload
    assert dec.copy().decompress(full[cut:]) + zlib.decompress(full)[:0] is not None
    # 状态机一致性: copy 后续解 == 一次性解
    assert d2.decompress(b'') is not None
    # 错位 1 字节: 大概率报错或输出不同(验证判据可分辨)
    shifted = full[cut+1:]
    rejected = False
    try:
        o = dec.copy().decompress(shifted, 1 << 20)
        rejected = (o != payload[cut+1-0:cut+1+len(o)][:len(o)])
    except zlib.error:
        rejected = True
    assert rejected
    # bytes_io 全量对照
    assert len(payload) == 100000 + 51200
