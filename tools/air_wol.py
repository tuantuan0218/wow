#!/usr/bin/env python3
"""air_wol.py — 对艾尔发 Wake-on-LAN 魔术包（UDP 广播，MAC×16）。
MAC 候选（均为随机化私有地址，随时会变）：
  7C:C3:85:84:20:F3（2026-12-20 18:4x arp 在线态实锤）
  7A:58:E0:D5:CA:0F（2026-12-20 23:5x ssh 在线态钉死，最新）
用法: python air_wol.py [--ip 192.168.1.255] [--ports 9,7,5353]
注意: 仅对「睡眠」有效（Wake for network access 需在艾尔节能设置开启）；
      关机/断电无效。
"""
import socket, sys, time

MACS = ["7C:C3:85:84:20:F3", "7A:58:E0:D5:CA:0F"]


def wol(bcast: str = "192.168.1.255", ports=(9, 7, 5353), rounds: int = 3) -> None:
    for i in range(rounds):
        for mac in MACS:
            pkt = bytes.fromhex("FF" * 6 + mac.replace(":", "").replace("-", "") * 16)
            for port in ports:
                s = socket.socket(socket.AF_INET, socket.SOCK_DGRAM)
                s.setsockopt(socket.SOL_SOCKET, socket.SO_BROADCAST, 1)
                s.sendto(pkt, (bcast, port))
                s.close()
                print(f"[{i+1}/{rounds}] magic packet {mac} -> {bcast}:{port}")
        time.sleep(0.3)


if __name__ == "__main__":
    bcast = "192.168.1.255"
    if "--ip" in sys.argv:
        bcast = sys.argv[sys.argv.index("--ip") + 1]
    wol(bcast)
