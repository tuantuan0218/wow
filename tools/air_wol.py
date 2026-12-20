#!/usr/bin/env python3
"""air_wol.py — 对艾尔发 Wake-on-LAN 魔术包（UDP 9 广播，MAC×16）。
MAC 7c-c3-85-84-20-f3（2026-12-20 18:4x arp 在线态实锤，.13/.7 均为此卡）。
用法: python air_wol.py [--ip 192.168.1.255]
注意: 仅对「睡眠」有效（Wake for network access 需在艾尔节能设置开启）；
      关机/断电无效。
"""
import socket, sys, time

MAC = "7C:C3:85:84:20:F3"


def wol(bcast: str = "192.168.1.255", rounds: int = 3) -> None:
    pkt = bytes.fromhex("FF" * 6 + MAC.replace(":", "").replace("-", "") * 16)
    for i in range(rounds):
        s = socket.socket(socket.AF_INET, socket.SOCK_DGRAM)
        s.setsockopt(socket.SOL_SOCKET, socket.SO_BROADCAST, 1)
        s.sendto(pkt, (bcast, 9))
        s.close()
        print(f"[{i+1}/{rounds}] magic packet -> {bcast}:9")
        time.sleep(0.3)


if __name__ == "__main__":
    bcast = "192.168.1.255"
    if "--ip" in sys.argv:
        bcast = sys.argv[sys.argv.index("--ip") + 1]
    wol(bcast)
