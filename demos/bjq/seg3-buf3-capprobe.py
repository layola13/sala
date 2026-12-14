#!/usr/bin/env python3
"""sajq seg3 prep-7: cumulative strs-cap probe.

A single ser_number write is bounded by the 2097152-digit scratch
cap, so the 134217728-byte strs capacity can only be crossed
cumulatively. Input: array of 100 numbers with 2000000 digits each
(tostring writes ~200MB into strs, crossing the cap mid-number).
Gate: buf3-asm must byte-match buf2-asm (rc + stdout); bjq result
reported for the known cap-residual record.
"""
import hashlib, subprocess

BJQ = "/media/vdb/xiaohuoji-work/bjq-50517/bin/bjq"
BUF2 = "/media/vdb/xiaohuoji-work/sajq-buf2-proto-53354/sajq-asm-buf2"
BUF3 = "/media/vdb/xiaohuoji-work/sajq-buf3-proto-53354/sajq-asm-buf3"

data = ("[" + ",".join("1" * 2000000 for _ in range(100)) + "]").encode()

def run(b):
    p = subprocess.run([b, "-c", "tostring"], input=data, capture_output=True, timeout=600)
    return p.returncode, len(p.stdout), hashlib.sha256(p.stdout).hexdigest()[:16], p.stdout

r2, l2, h2, o2 = run(BUF2)
r3, l3, h3, o3 = run(BUF3)
rb, lb, hb, ob = run(BJQ)
print("buf2 rc=%s len=%d sha=%s" % (r2, l2, h2))
print("buf3 rc=%s len=%d sha=%s" % (r3, l3, h3))
print("bjq  rc=%s len=%d sha=%s" % (rb, lb, hb))
print("buf3==buf2:", (r3, o3) == (r2, o2))
print("buf3==bjq:", (r3, o3) == (rb, ob))
