# RESULT esa small/files traversal pricing (muse 55654)

## 定价（strace -c, 5000 small files --files）
- 改前每文件：read_link statx + list_dir openat(ENOTDIR)
  + read_file open/readv x2 + io:format writev x2，
  mmap/munmap x3；--files 2.79s，-r 3.10s。
- read_dir_entries 本身对每条目 statx（runtime 定 kind），
  esa 侧消不掉；但 esa 侧三重探测可消。

## 改动
- file:list_dir 名称首字节编码 d_type kind
  （1 regular / 2 dir / 3 symlink / 255 other），
  sagrep walk 按 kind 分发：regular 直达
  process_file/打印，dir 直递归，symlink 按
  --files/-r 语义，255 回退旧探测。
- ResNames 增 kinds 字段（case {ok,Names,Kinds} 可绑）。

## 验证
- verify_esa.py 24/24 fails=0。
- 本地计时（load 约 5）：--files 2.79->0.72s，
  small -r 3.10->1.48s。
- 八格同窗待 load 回落重跑（首跑 load 19，high 超时，
  作废）；结果补记于交卷 DM。

## 八格（repeats 15，load before 约 6.9/20/16，期间冲高）
sagrep/rg：low 16.06x、high 25.76x（load 伪影）、
high-c 3.56x、high-i 9.02x、sci-r 8.44x、
small 9.23x (1603ms)、-l 3.59x (311ms)、
--files 6.73x (102ms)。未超越 rg。
small 29.05->9.23、-l 6.21->3.59 为本段收益。
