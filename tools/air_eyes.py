#!/usr/bin/env python3
# -*- coding: utf-8 -*-
"""air_eyes.py — 艾尔眼睛：拉最新 Harness 截屏附件 → 本地裁剪+放大+对比度 → WinRT OCR → 抽取线索。
只读。输出: 截图时间 / OCR 文本 / AG 线索(lv, xp, 区域) / WoWChatLog 状态。
用法: python tools/air_eyes.py [--keep]
"""
import os
import re
import subprocess
import sys
import time

sys.path.insert(0, r'D:\tdsh\pymods')
sys.path.insert(0, r'D:\tdsh\wow\tools')

ATT = '/Users/zhaozicheng/.dsh/attachments/v1/objects'
OUT = r'D:\tdsh\wow\.longtask'
OCR_PS1 = os.path.join(OUT, '_ocr_screen.ps1')


def newest_attachment(cli):
    _, o, _ = cli.exec_command('ls -t %s/*/* 2>/dev/null | head -1' % ATT)
    p = o.read().decode().strip()
    return p


def main():
    from air_push import connect  # sftp 已有通道
    from air_level_check import read_level
    cli = connect()
    try:
        remote = newest_attachment(cli)
        if not remote:
            print('EYES: NO_ATTACHMENT')
            return 2
        _, o, _ = cli.exec_command("stat -f '%%Sm' -t '%%H:%%M' '%s'" % remote)
        mtime = o.read().decode().strip()
        local = os.path.join(OUT, 'air_eye_latest.jpg')
        sftp = cli.open_sftp()
        sftp.get(remote, local)
        sftp.close()
    finally:
        cli.close()
    from PIL import Image, ImageEnhance
    im = Image.open(local).convert('L')
    im = ImageEnhance.Contrast(im).enhance(1.8)
    im.resize((im.width * 2, im.height * 2), Image.LANCZOS).save(
        os.path.join(OUT, 'air_eye_x2.png'))
    txt_f = os.path.join(OUT, 'air_eye_ocr.txt')
    ps = ("& '%s' -Path '%s' | Out-File -Encoding utf8 '%s'"
          % (OCR_PS1, os.path.join(OUT, 'air_eye_x2.png'), txt_f))
    subprocess.run(['powershell.exe', '-NoProfile', '-ExecutionPolicy', 'Bypass',
                    '-Command', ps], capture_output=True, timeout=180)
    # HUD 区域单独 3x 放大 OCR（AutoGrind60 HUD 在左上角大字）
    hd = im.crop((0, 0, 950, 230))
    hd = ImageEnhance.Contrast(hd).enhance(2.2)
    hd.resize((hd.width * 3, hd.height * 3), Image.LANCZOS).save(
        os.path.join(OUT, 'air_eye_hud.png'))
    hud_f = os.path.join(OUT, 'air_eye_hud.txt')
    ps2 = ("& '%s' -Path '%s' | Out-File -Encoding utf8 '%s'"
           % (OCR_PS1, os.path.join(OUT, 'air_eye_hud.png'), hud_f))
    subprocess.run(['powershell.exe', '-NoProfile', '-ExecutionPolicy', 'Bypass',
                    '-Command', ps2], capture_output=True, timeout=180)
    htxt = open(hud_f, encoding='utf-8-sig').read().split('---BOXES---')[0].strip()
    hflat = re.sub(r'\s+', '', htxt)
    print('HUD_OCR: ' + hflat[:120].encode('gbk', 'replace').decode('gbk', 'replace'))
    txt = open(txt_f, encoding='utf-8-sig').read().split('---BOXES---')[0].strip()
    flat = re.sub(r'\s+', '', txt)
    lv = re.search(r'[lL][vV](\d+)', flat)
    xp = re.search(r'[xX][pP](\d+)', flat)
    print('EYES: shot=%s size=%dB' % (mtime, os.path.getsize(local)))
    _safe = txt.replace('\n', ' ')[:300].encode('gbk', 'replace').decode('gbk', 'replace')
    print('OCR: ' + _safe)
    print('HINT: lv=%s xp=%s' % (lv and lv.group(1), xp and xp.group(1)))
    # 画面状态粗判（OCR 关键词）：加载界面 / 选人界面 / 世界内
    if '窍门' in flat or '正 在 加 载' in txt.replace(' ', ''):
        scene = 'LOADING'
    elif '角 色 列 表' in txt or '进 入 魔 兽 世 界' in txt:
        scene = 'CHAR_SELECT'
    elif '魔 兽 世 界' in txt and ('综 合' in txt or '说' in txt or '喊' in txt):
        scene = 'IN_WORLD?'
    elif re.search(r'寒 脊 山 谷|丹 莫 罗', txt):
        scene = 'IN_WORLD?'  # 小地图区域名（实证: 寒脊山谷/丹莫罗=新手区）
    else:
        scene = 'UNKNOWN'
    print('SCENE: ' + scene)
    lvl, src, _ = read_level()
    print('LEVEL_CHECK: %s (%s)' % ('none' if lvl is None else lvl, src))
    return 0


if __name__ == '__main__':
    sys.exit(main())
