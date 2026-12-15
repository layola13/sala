# esa 速度段 RESULT（muse 54631）

借用 Bytes 参数 + Vec 批量 append/缓冲，目标八格减半、差分 24/24 不退。

## 改动（erlsa-io，esa-emit）

1. **借用 Bytes 参数**：plain `Ty::Bytes` 参数发射为 `&Bytes`（slaparams.rs）；子句环境把变量绑为 `(*nm)`（scalarpat.rs），既有 `bytes_len(&code)` / `code.data` 生成点全部照常工作；调用点传 `&value`，非平凡 code 先落临时变量（call.rs）。`materialize` 对 `(*x)` 改走 `bytes_clone(&(*x))`，避免 move out of borrowed（print.rs）。
2. **借用 list 数组参数**：`Ty::List` 参数发射为 `&[T; N]`，环境 arr 绑 `(*nm)`，调用点传 `&arr`。`walk_names` 的 `[Bytes;512]`、`run/process_operands` 的 `[Bytes;64]` 不再按值深拷贝递归。
3. **Vec 批量 append**：`emit_copy_buffer` 分块 2048→65536（PTR_COPY_BYTES + push 循环）；注：盒上 cb-seg94 插件的 SLA 不认 `Vec::with_capacity` / `reserve`（Undefined call，实测），本机新 sa 认——故未用 reserve，容量预留等盒上工具链更新后可加。
4. **免 clone 包装**：新增 helper `esa_bytes_wrap(Vec<u8>) -> Bytes`（print.rs，uses_io 时发射），read_file/get_line/getenv 三处 ResBytes 构造改走它，省掉 `bytes_from_vec` 的整文件 clone。直接 `Bytes { data: out }` 在 match/if 分支内会 double-free（scope free），经 helper 参数 move 干净（本地探针验证）。
5. **scan_lines 输出缓冲**：匹配行（path:/lineno:/line/newline）append 进 64 KiB Vec 缓冲，满时一次 `sa_io_write_all` 直写 `&ob.data[0]`，尾部 flush。原先每匹配行约 2 次 write_all 系统调用。lineno 手工十进制 push，不再 format+write。
6. **scan_lines hit 后紧跳**：命中后紧循环跳到行尾，不再逐字节做 match 检查。

## 验证

- 差分 verify_esa.py：**24 queries, fails=0**（含 long line 255KB、binary、stdin、-r 符号链接）。
- binary2 exam：输出 `{7,5,5}` / `"hello"` / `{1,2,255}` 与 golden 一致。
- io_probe：args（含空参保留）、list_dir、HOME、get_line 正常，halt 退出码 3。
- cargo test：rc=0（0 tests）。
- 中途两处自查抓到并修掉：write-range chunk 2048 与 cap 65536 不一致致 long line PANIC 87；hit 紧跳越过换行致 13 项差分失败。修后复验全绿。

## 八格（sala verify.py bench --repeats 15，盒上）

本轮 load before 15.37/18.10/19.30（上一轮交卷时 2.96/4.26/6.16），绝对值不可直接比；同窗 rg 比值与绝对值双列。sci src 507 files / 9,098,858 bytes，rg 14.1.0。

| 格 | 上轮 sagrep ms（load~3） | 本轮 sagrep ms（load~15） | 本轮 rg ms | 本轮比值 | 上轮比值 |
|---|---:|---:|---:|---:|---:|
| 100 MB low | 1646.4 | 1563.5 | 61.5 | 25.41× | 44.38× |
| 100 MB high | 3323.6 | 1664.3 | 187.4 | 8.88× | 24.92× |
| 100 MB high / -c | 1655.2 | 1403.1 | 121.6 | 11.54× | 21.32× |
| 100 MB high / -i | 3547.1 | 1466.8 | 328.0 | 4.47× | 17.26× |
| sci src / -r | 358.2 | 218.8 | 15.2 | 14.35× | 27.05× |
| 5000 small / -r | 1289.6 | 894.4 | 30.7 | 29.14× | 57.04× |
| sci src / -l | 295.8 | 240.6 | 13.2 | 18.26× | 27.83× |
| sci src / --files | 202.0 | 153.6 | 8.5 | 17.98× | 29.03× |

诚实结论：load 高 5 倍下绝对值仍全面低于上轮；high/-i 两格绝对减半以上，其余格比值约减半（low 44→25、5000 57→29、sci-r 27→14）。仍慢 rg 4.5–29 倍，未超越。下一杠杆：盒上工具链更新后 Vec reserve 预留、read_file 零拷贝接管、scan 首字节向量化/跳表。
