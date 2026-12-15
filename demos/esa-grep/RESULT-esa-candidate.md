# RESULT esa whole-file first-byte candidate (muse 55604)

## 定价
- registry 段整文件窗口仍慢：wvec 预填 push 逐字节（100MB
  文件 1 亿次 push）是主项，不是 memcpy。
- 逐行双 memchr（le+cand）调用开销大于标量扫。

## 改动
- esa_scan_raw helper（print.rs 发射）：buf handle 入参，
  helper 内取 registry ptr；整文件首字节 memchr 候选，
  chunk 拷贝验证，命中才定行界（le memchr、ls 反向 chunk
  扫描），输出行切片 PTR_COPY 进 16KiB obuf；suppress
  零预填。scan_file 非 icase、pattern 1..=4096 走 helper，
  binary memchr 全文件；icase 整文件窗口 fallback，
  其余 64KiB 窗口。
- scan_lines 同步改候选驱动（stdin/scan_bin 路径）。

## 验证
- cross/stdin 探针过；verify_esa.py 24/24 fails=0
  （sagrep 721928 B，2026-12-16 04:56）。
- 八格 repeats 15，load before 10.62/7.53/6.30，
  after 3.27/4.55/5.19，sagrep/rg：low 11.29x (2097ms)、
  high 5.02x (3889ms)、high-c 3.55x (1098ms)、
  high-i 5.73x (6302ms)、sci-r 7.66x (698ms)、
  small 29.05x (3193ms)、-l 6.21x (505ms)、
  --files 6.23x (497ms)。未超越 rg。
- 对 registry 段（load 不同，仅参考）：low 33.67->11.29、
  high-c 7.37->3.55、-l 29.57->6.21、--files 45.88->6.23；
  small 基本不变（29.19->29.05，文件遍历/打开主项）。
