# esa absent定价（muse 58760）
indexOfAny 融合锚点+NUL 实测慢（absent 163.3 对 prev41.0）且 verify 1 fail，已回退。
absent 残差为尾部 NUL 全扫一遍；memchr 本体已近 rg，差在双遍。
