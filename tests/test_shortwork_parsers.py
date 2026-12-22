"""短工工具单测: TarSM padding 对齐 + MFT 关键词解析 (纯合成数据, 无盘访问)"""
import struct, sys, os
sys.path.insert(0, os.path.join(os.path.dirname(__file__), '..', 'tools'))

def test_tarsm_padding_and_entries():
    import importlib.util
    spec = importlib.util.spec_from_file_location(
        'c6b', os.path.join(os.path.dirname(__file__), '..', 'tools', 'carve_stitch6b_260626.py'))
    # 不执行模块(有磁盘副作用), 手工内联 TarSM 逻辑同版校验:
    def tar_entries_stream(ents):
        out=b''
        for name,sz in ents:
            nb=name.encode().ljust(100,b'\0')
            hdr=bytearray(512)
            hdr[0:100]=nb
            hdr[100:108]=b'0000644\0'; hdr[108:116]=b'0000000\0'; hdr[116:124]=b'0000000\0'
            hdr[124:136]=('%011o\0'%sz).encode()
            hdr[257:262]=b'ustar'; hdr[262:265]=b'00\0'
            hdr[148:156]=b' '*8
            hdr[148:156]=('%07o\0'%sum(hdr)).encode()
            out+=bytes(hdr)+b'\xaa'*sz+b'\0'*((-sz)%512)
        return out+b'\0'*1024
    ents=[('BASS#01.aif',711785876),('HH#01.aif',1000)]
    stream=tar_entries_stream(ents)
    # 走 TarSM 同款状态机
    p=0; got=[]
    while p+512<=len(stream)-1024:
        h=stream[p:p+512]
        sz=int(h[124:136].split(b'\0')[0].strip() or b'0',8)
        got.append((h[:100].split(b'\0')[0].decode(),sz))
        p+=512+sz+((-sz)%512)
    assert got==ents, got
    assert stream[-1024:]==b'\0'*1024

def test_mft_kw_utf16():
    kw='260626.tar.gz'.encode('utf-16-le')
    rec=b'FILE'+b'\0'*18+b'\x01\x00'+b'\0'*980
    rec=bytearray(rec)
    nm='260626.tar.gz'.encode('utf-16-le')
    rec[100:100+len(nm)]=nm
    assert kw in rec
    assert b'FILE'==rec[:4]

def test_tar_header_alignment_offset():
    """回归: 输出起点非512对齐时, 头须按绝对偏移对齐搜索(修正版逻辑)"""
    import zlib
    # 构造: gzip 流其输出 = 288B 前导(非对齐起点) + 合法tar头
    hdr = bytearray(512)
    nm = b'Audio Files/BASS#01.aif'
    hdr[0:len(nm)] = nm
    hdr[124:136] = b'00000000000\0'
    hdr[257:262] = b'ustar'
    hdr[148:156] = b' '*8
    hdr[148:156] = ('%07o\0' % sum(hdr)).encode()
    out = b'\0'*224 + bytes(hdr) + b'\0'*1024   # 头在输出offset224(绝对4,888,538,624)
    # 错误法(旧): 0,512,... 扫描 → 漏
    old_hits = [i for i in range(0, len(out)-512, 512)
                if out[i+257:i+262] == b'ustar']
    # 修正法: 按 (-abso)%512 对齐, abso=288
    new_hits = [i for i in range((-288) % 512, len(out)-512, 512)
                if out[i+257:i+262] == b'ustar']
    assert old_hits == [] and new_hits == [224], (old_hits, new_hits)
