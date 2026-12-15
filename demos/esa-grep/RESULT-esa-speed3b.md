# esa Horspool 根因定位与落地（Muse 55051，2026-12-15）

## 根因（探针层定位）
- 速度段3 跳跃漏匹配根因是算法守卫缺失，不是 SLA 语义：跳跃在 i 恰为首字节候选时仍按窗口末字节跳距前进，跳过匹配起点。
- 证据链：scanprobe6/10 同构返回 0（应 2）；去跳跃返回 2；跳表读数正确；scanprobe14 轨迹 i=0 跳到 2（漏 n）；改名隔离（12/13）仍 0；跳距修正（15/16）仍 0；加当前字节候选守卫 scanprobe18 返回 2。

## 落地
- scan_lines 加 Horspool skip 表（Vec<i64> 256 项 push 填充，icase 双写），跳跃三守卫：当前字节非首字节候选（含 icase 大写）、不越换行、不越候选字节。
- 差分 verify_esa.py 24 queries fails=0。

## 八格同窗（repeats 15，load before 42.68/41.93/42.87，after 41.14/43.48/43.63）
中位 sagrep/rg/倍数：low 3192.7/84.9/37.59x；high 3807.6/441.1/8.63x；high/-c 3126.5/190.6/16.41x；high/-i 3789.5/669.2/5.66x；sci src/-r 407.0/35.8/11.38x；5000 small/-r 1821.2/68.6/26.55x；sci src/-l 581.5/24.4/23.83x；sci src/--files 327.4/16.9/19.39x。
诚实结论：load 约段2 的 1.3 倍、段1 的 2.7 倍，绝对值不可直接比；倍数同量级，未超越 rg。跳表收益被 read_file 逐字节 push 残差与 load 噪声淹没，下一步仍是 Vec reserve（等盒上工具链）或 read_file 零拷贝。
