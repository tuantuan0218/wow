#!/usr/bin/env python3
import zlib, os, time, hashlib
TARGET=8572761508; OUT=r'D:\tdsh\recover_260626.tar.gz'; BASE=1048576
def log(m):
    print(time.strftime('%H:%M:%S'),m,flush=True)
    open(r'D:\tdsh\recover6.log','a').write(time.strftime('%H:%M:%S')+' '+str(m)+'\n')
dev=os.open(r'\\.\PhysicalDrive1',os.O_RDONLY|getattr(os,'O_BINARY',0))
def rd(cl,n):
    os.lseek(dev,BASE+cl*4096,0); return os.read(dev,n*4096)
cur_dict={'sz':0}
class TarSM:
    def __init__(self):
        self.rem=0; self.pad=0; self.done=False
    def feed(self, data, on_hdr):
        p=0
        while p<len(data):
            if self.done: return p
            if self.pad>0:
                take=min(self.pad,len(data)-p); p+=take; self.pad-=take
            elif self.rem>0:
                take=min(self.rem,len(data)-p); p+=take; self.rem-=take
                if self.rem==0: self.pad=(-cur_dict['sz'])%512
            else:
                if p+512>len(data): return p
                hdr=data[p:p+512]; p+=512
                if hdr==b'\0'*512:
                    self.done=True; log('tar 终止块'); return p
                if hdr[257:262] not in (b'ustar',b'ustar '):
                    log(f'!! 非法tar头 @{hdr[:40]!r}'); raise ValueError('bad hdr')
                name=hdr[:100].split(b'\0')[0].decode('utf8','replace')
                try: sz=int(hdr[124:136].split(b'\0')[0].strip() or b'0',8)
                except Exception: sz=0
                cur_dict['sz']=sz
                on_hdr(name,sz); self.rem=sz
        return p
# 基线
out=open(OUT,'r+b'); out.seek(0); base=out.read(); out.seek(0,2)
dec=zlib.decompressobj(31)
tar=dec.decompress(base)
sm=TarSM()
def on_hdr(n,s):
    log(f'entry {n!r} {s}')
sm.feed(tar,on_hdr)
log(f'基线 {len(base)}B tar={len(tar)}B entry={cur}')
written=len(base); total_out=len(tar)
def rem_now(): return sm.rem
matches_seen=0; cand=[]
t0=time.time()
while written<TARGET and time.time()-t0<8*3600:
    try: lines=open(r'D:\tdsh\matches.txt').read().split()
    except FileNotFoundError: time.sleep(30); continue
    new=[int(x) for x in lines[matches_seen:]]
    if not new: time.sleep(30); continue
    matches_seen=len(lines); cand.extend(new)
    log(f'候选 {len(cand)} (seen {matches_seen})')
    while cand and time.time()-t0<8*3600:
        P=cand.pop(0)
        d2=dec.copy(); s2=TarSM(); s2.rem=sm.rem; s2.done=sm.done
        got=b''; fed=0; locked=False; R0=sm.rem
        try:
            while len(got)<R0+512 and fed<700_000_000:
                buf=rd(P+fed//4096,256)
                if not buf: break
                o=d2.decompress(buf); got+=o; fed+=len(buf)
        except zlib.error:
            continue
        if len(got)<R0+512: continue
        hdr=got[R0:R0+512]
        if hdr[:1]==b'\0': continue
        if hdr[257:262] not in (b'ustar',b'ustar '): continue
        try: chk=int(hdr[148:156].split(b'\0')[0].strip() or b'0',8)
        except Exception: continue
        if chk!=sum(hdr[:148])+8*0x20+sum(hdr[156:512]): continue
        # 锁定! 顺读到 stall
        nm,sz=None,0
        d3=d2; s3=TarSM(); s3.rem=0  # 头已消费
        # 先解析锁定的头
        name=hdr[:100].split(b'\0')[0].decode('utf8','replace')
        sz=int(hdr[124:136].split(b'\0')[0].strip() or b'0',8)
        extra=got[R0+512:]
        rem_after=sz-len(extra)
        if rem_after<0:
            # 片段内还有更多头 — 喂 extra 走状态机
            try: s3.feed(extra,on_hdr)
            except ValueError: continue
            rem_after=s3.rem
        log(f'锁定 lcn={P} fed={fed} entry={name!r} sz={sz}')
        # 继续顺读直到 stall
        while True:
            buf=rd(P+fed//4096,256)
            if not buf: break
            try:
                o=d3.decompress(buf)
                fed+=len(buf); got+=o
                try: s3.feed(o,on_hdr)
                except ValueError: pass
            except zlib.error:
                lo,hi=0,len(buf)
                while lo<hi:
                    mid=(lo+hi)//2+1
                    d4=d3.copy()
                    try: d4.decompress(buf[:mid]); lo=mid
                    except zlib.error: hi=mid-1
                fed+=lo-1
                break
        # 精确片段字节数=fed (fed 是 4096 对齐读, 包含有效前缀)
        valid=fed
        out.write(rd(P, (valid+4095)//4096)[:valid]) if False else None
        frag=rd(P,(valid+4095)//4096)[:valid]
        out.write(frag)
        written+=valid
        dec=d3; sm=s3 if s3.rem or True else sm
        sm.rem=s3.rem
        log(f'片段写入 {valid}B cum={written} ({100.0*written/TARGET:.2f}%)')
        break
log(f'结束 written={written}')
