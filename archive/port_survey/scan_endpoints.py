"""对客户端真实接触过的端点做限速 connect 级扫描。

约束：并发<=10，相邻探测发射间隔>=50ms，超时 2s，仅 connect 级。
目标来自 netstat 采样中客户端 (Wow.exe / Battle.net) 实际连接过的远端。
"""
from __future__ import annotations

import asyncio
import time

TARGETS = [
    "47.96.139.53",     # 07:16:24 首连（realmlist 先导）
    "116.62.141.255",   # 持续 :3724（主游戏连接）
    "121.41.170.161",   # 07:16:33 瞬态
    "47.111.91.172",    # 持续 :3724（第二连接）
    "118.31.18.157",    # Battle.net 认证网关 :1119
]

GAME_PORTS = [
    3724, 8085, 8086, 8087, 1119, 14800, 7878, 9081, 9082, 1001, 1002,
    1003, 1004, 6881, 6882, 6883, 6884, 3653, 6112, 6113, 6114, 1118, 1120,
]

# 1-1024 全量 + 游戏惯例 + netstat 见过的应用端口
PORTS = set(range(1, 1025)) | set(GAME_PORTS) | {443, 8081, 7826, 12888, 2449, 850, 5938}
PORTS = sorted(PORTS)

CONCURRENCY = 10
STAGGER = 0.05  # 相邻探测发射间隔（秒）
TIMEOUT = 2.0

async def probe(ip: str, port: int, sem: asyncio.Semaphore):
    async with sem:
        try:
            fut = asyncio.open_connection(ip, port)
            reader, writer = await asyncio.wait_for(fut, TIMEOUT)
            writer.close()
            try:
                await writer.wait_closed()
            except Exception:
                pass
            return port
        except Exception:
            return None

async def scan(ip: str):
    sem = asyncio.Semaphore(CONCURRENCY)
    tasks = []
    last_launch = 0.0
    results = []
    loop = asyncio.get_event_loop()
    # 分批：每批 CONCURRENCY 个，批间保持 STAGGER 节奏
    for port in PORTS:
        # 保证相邻发射 >=50ms
        now = loop.time()
        wait = last_launch + STAGGER - now
        if wait > 0:
            await asyncio.sleep(wait)
        last_launch = loop.time()
        while len([t for t in tasks if not t.done()]) >= CONCURRENCY:
            done, _ = await asyncio.wait(tasks, return_when=asyncio.FIRST_COMPLETED)
            for d in done:
                r = d.result()
                if r is not None:
                    results.append(r)
            tasks = [t for t in tasks if not t.done()]
        tasks.append(asyncio.create_task(probe(ip, port, sem)))
    if tasks:
        done, _ = await asyncio.wait(tasks)
        for d in done:
            r = d.result()
            if r is not None:
                results.append(r)
    return sorted(results)

async def main():
    t0 = time.time()
    for ip in TARGETS:
        t1 = time.time()
        open_ports = await scan(ip)
        print(f"[SCAN] {ip} open={open_ports} elapsed={time.time()-t1:.1f}s", flush=True)
    print(f"[DONE] total {time.time()-t0:.1f}s", flush=True)

asyncio.run(main())
