# esa 速度段2（Muse 54889，2026-12-15）

## 定价残差
- 10MB bench10.txt `-c`：sagrep 约 110–234ms，rg 约 14–22ms（load 约 26）。
- 残差链：read_file 经 emit_copy_buffer 逐字节 push 进 Vec（chunk 数组 65536 但 cap 误留 2048，速度段1 的不一致）；scan_lines 逐字节首字节检查；Vec 无 reserve（盒上插件不认 with_capacity/reserve）致反复 realloc+copy。

## 改动
- `emit_copy_buffer` chunk cap 2048 → 65536，与数组尺寸一致（expr_call.rs 一处）。PTR_COPY_BYTES 批量拷入 chunk 后仍逐字节 push，但外层循环次数降 32 倍。
- 未动 scan 语义、输出缓冲、借用参数。

## 验证
- cargo build rc=0；esa emit rc=0；build-exe（cb-seg94 sa，SA_PLUGIN_DEV=1，PATH 含 /tools/zig 0.17.1）rc=0。
- 差分 verify_esa.py：24 queries, fails=0, rc=0（与 GNU grep -F 逐字节）。
- smoke：`-c needle` 0 rc=1（无命中），`-c lorem` 125000 rc=0。

## 八格同窗（repeats 15，load before 32.76/29.10/21.81，after 32.84/29.62/24.30）
中位 sagrep / rg / 倍数：low 1921.0/57.2/33.59×；high 2040.6/280.1/7.28×；high/-c 1697.0/164.1/10.34×；high/-i 3046.0/545.1/5.59×；sci src/-r 662.6/32.9/20.12×；5000 small/-r 1405.5/48.7/28.84×；sci src/-l 361.3/24.4/14.83×；sci src/--files 300.8/15.0/20.05×。
诚实结论：load 约为速度段1（约15）两倍，绝对值不可直接比；同窗倍数与速度段1（4.47–29.14×）同量级，未超越 rg，不冒充。chunk 修复的收益被 load 噪声淹没，10MB 交错轮转中位新版约 270ms vs 旧版约 247–416ms，无可分辨差异——残差主项是逐字节 push 本身而非 chunk 次数。
下一杠杆：盒上工具链更新后 Vec reserve；read_file 零拷贝接管 registry buffer；scan 首字节跳表/向量化。均待派单。
