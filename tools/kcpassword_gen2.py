# kcpassword_gen2.py — 生成 /etc/kcpassword（真密码 kl;'，auto-login 用）
key = bytes([0x7D, 0x89, 0x73, 0x74, 0x90, 0x4A, 0x9C, 0x8F])
pw = "kl;'".encode()
enc = bytearray(pw[i] ^ key[i % 8] for i in range(len(pw)))
while len(enc) % 12 != 0 or len(enc) < 12:
    enc.append(key[len(enc) % 8])
open(r'D:\tdsh\wow\.longtask\kcpassword2.b64', 'w').write(__import__('base64').b64encode(bytes(enc)).decode())
print('len', len(enc))
