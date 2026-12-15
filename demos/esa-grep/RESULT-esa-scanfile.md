# esa read_file 零拷贝方案B（Muse 55102，2026-12-15）

## 实现
- scan_lines 发射抽成 emit_scan_lines(w, hc, pc, fc, pac, pxc, winbase, size)，窗口基址参数化；原 binary:scan_lines 行为不变（差分复验 24/24）。
- 新增 file:scan_file(Path, Pat, Flags, DispPath, Prefix) 生产者：sa_fs_read_file registry buffer 按 64KiB 窗口 PTR_COPY_BYTES 进复用 Vec-backed Bytes（容量只填一次、后续原地覆写），窗口不拆行（推进到最后换行后），逐窗 emit_scan_lines，binary 检测同窗完成，返回 {ok, Count + Binary*2^40}（err 槽打包），registry buffer 返回前 free。不再整文件逐字节 push materialize。
- sagrep：-c/-l（suppress）走 scan_file；普通模式保留 materialized guarded 路径（二进制行抑制须打印前知 binary，窗口扫描做不到）；stdin 不变。
- 界限：>64KiB 单行在 suppress 路径按片扫描，pattern 跨片边可漏（差分语料外）；普通模式无此界限。

## 验证
- 差分 verify_esa.py 24 queries fails=0（抽取后、scan_file 接入后各一轮）。
- 八格同窗 repeats 15，load before 30.87/31.08/30.96，after 35.71/38.88/35.71：中位 sagrep/rg 倍数 low 2833.9/32.02x；high 2816.8/4.90x；high/-c 1979.1/13.31x；high/-i 3676.2/3.74x；sci src/-r 395.9/12.51x；5000 small/-r 1696.7/33.75x；sci src/-l 344.0/15.16x；--files 158.6/13.20x。未超越 rg；-c/-l 格走零拷贝窗口，普通格仍 materialize，残差主项仍是普通模式整文件 push + scan 逐字节。
