#!/usr/bin/env python3
"""A bad line between two games on this machine: takes UDP on one port, hands it to another and back, each way later by
delay +- jitter and with some of it lost.   lossy.py <listen> <to> <delay ms> <jitter ms> <loss %> [seconds]"""
import heapq, random, select, socket, sys, time

at, to = int(sys.argv[1]), int(sys.argv[2])
delay, jitter, loss = (float(x) for x in sys.argv[3:6])
end = time.monotonic() + (float(sys.argv[6]) if len(sys.argv) > 6 else 600)
front = socket.socket(socket.AF_INET, socket.SOCK_DGRAM)
front.bind(("127.0.0.1", at))
back = {}              # who knocks -> the socket that speaks for him
who = {}
queue, n = [], 0
rng = random.Random(at)
while time.monotonic() < end:
    wait = min(0.25, max(0.0, queue[0][0] - time.monotonic())) if queue else 0.25
    for s in select.select([front] + list(back.values()), [], [], wait)[0]:
        try: p, a = s.recvfrom(65536)
        except OSError: continue
        if s is front:
            if a not in back:
                q = socket.socket(socket.AF_INET, socket.SOCK_DGRAM)
                q.bind(("127.0.0.1", 0))
                back[a] = q
                who[q] = a
            out = (back[a], ("127.0.0.1", to))
        else: out = (front, who[s])
        if rng.random() * 100.0 < loss: continue
        n += 1
        heapq.heappush(queue, (time.monotonic() + max(0.0, delay + rng.uniform(-jitter, jitter)) / 1000.0, n, out, p))
    now = time.monotonic()
    while queue and queue[0][0] <= now:
        _, _, (s, a), p = heapq.heappop(queue)
        try: s.sendto(p, a)
        except OSError: pass
