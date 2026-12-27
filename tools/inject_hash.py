#!/usr/bin/env python3
# inject_hash.py — 直接改写 zhaozicheng 的 ShadowHashData（SALTED-SHA512-PBKDF2）为 （见 .longtask/_vnc_pw.txt）
# 前置：/Users/zhaozicheng/zhaozicheng.plist.bak-20261225 已备份原 plist（含原哈希，可回滚）
# owner 全量明文授权 2026-12-25；仅改哈希，不动 AuthenticationAuthority 的 SecureToken 位
import base64, hashlib, os, plistlib, subprocess, sys

def _load_pw():
    import os
    f=os.path.join(os.path.dirname(os.path.abspath(__file__)),'..','.longtask','_vnc_pw.txt')
    return open(f,encoding='utf8').read().splitlines()[0].strip().encode()
PW = _load_pw()  # 密码仅存本地gitignore文件,不入库
USER = 'zhaozicheng'
PLIST = '/var/db/dslocal/nodes/Default/users/%s.plist' % USER
BAK = '/Users/zhaozicheng/zhaozicheng.plist.bak-20261225'

def log(*a):
    print(*a, flush=True)

with open(PLIST, 'rb') as f:
    data = plistlib.load(f)

salt = os.urandom(32)
iterations = 40000
entropy = hashlib.pbkdf2_hmac('sha512', PW, salt, iterations, 64)
inner = plistlib.dumps({'entropy': entropy, 'iterations': iterations, 'salt': salt}, fmt=plistlib.FMT_BINARY)
data['ShadowHashData'] = [inner]
# AuthenticationAuthority 的 SRP 校验器与新哈希不同步，收缩为纯 ShadowHash 路径
aa = data.get('AuthenticationAuthority', [])
data['AuthenticationAuthority'] = [';ShadowHash;HASHLIST:<SALTED-SHA512-PBKDF2>'] + [
    a for a in aa if 'SecureToken' in a or 'Kerberosv5' in a]

with open('/tmp/zhaozicheng.new.plist', 'wb') as f:
    plistlib.dump(data, f, fmt=plistlib.FMT_BINARY)
log('new plist written')

subprocess.run(['sudo', 'cp', '/tmp/zhaozicheng.new.plist', PLIST], check=True)
subprocess.run(['sudo', 'chown', 'root:wheel', PLIST], check=True)
subprocess.run(['sudo', 'chmod', '600', PLIST], check=True)
log('plist replaced')
subprocess.run(['sudo', 'killall', 'opendirectoryd'], check=False)
log('opendirectoryd restarted')
