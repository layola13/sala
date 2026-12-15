# esa >64KiB 单行跨片 pattern（Muse 55141，2026-12-15）

## 探针（先失败后修复口径）
- cross.txt：单行 a*65533+needle+b*100，needle 跨 65536 边界，另加第二行 needle；cross2.txt 仅跨界一处；crossbin.txt 跨界+同窗 NUL。
- 修复前实测：-c/-l/普通/二进制同窗均与 GNU grep -F 一致（-c 2/1、-l 命中、binary notice）。原因：窗口推进到最后换行后，跨界行整行落入下一窗重扫，pattern 不漏；原 RESULT 界限表述过宽。真漏检只剩行长 >128KiB 且 pattern 跨第二片边、或 pattern 本身 >64KiB。
- 修复：长行片（窗内无换行且有后续数据）加 overlap 尾巴 = pattern 长（上限 4096），本片只扫 eff-overlap，尾巴下一窗重扫；不退回整文件 materialize。pattern >4096 且跨片仍可漏（残差）。
- 修复后探针全过（同上输出），差分 24/24 fails=0。

## 八格同窗（repeats 15，load before 43.18/59.52/49.30，after 24.90/35.20/41.72）
中位 sagrep 倍数：low 2917.2/29.01x；high 2679.2/7.79x；high/-c 2372.0/16.73x；high/-i 2567.2/5.27x；sci src/-r 282.9/12.45x；5000 small/-r 1689.0/31.44x；sci src/-l 369.6/18.67x；--files 200.5/19.56x。未超越 rg，load 波动大，倍数同量级。

## 普通模式零拷贝定价（并入，不扩大实现面）
- 普通模式仍 materialized guarded：整文件逐字节 push + binary 预扫。零拷贝化需 scan_file 两趟（先 binary 检测趟、再打印趟）或输出缓冲回放；两趟窗口拷贝仍远低于逐字节 push，预计普通格残差主项可去掉。实现面：scan_file 加 mode 参数或 sagrep 两次调用（第二次强制打印），差分门可验。等派单。
