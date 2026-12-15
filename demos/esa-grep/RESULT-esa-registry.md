# RESULT esa registry / whole-file window (muse 55488)

## 定价与探针
- 窗口拷贝是 memcpy，非主项；小文件主项是每文件 64KiB wvec 预填 push。
- SLA 无 ptr 字节读：`*PTR_BYTE_ADD(p,1)` DereferenceNonPointer，
  `let p: *u8 = &v[0]` TypeMismatch（2026-12-16 探针，cb-seg94）。
- PTR_SCAN_U8 宏参数带 cast / ptr 变量直传会 codegen 失败
  （error.CodegenError）；ptr/count/byte 先物化为变量则通过。
  这也是 memchr 段（73e69fa）与预扫段（1a1f117）二进制未真正
  重建的原因：build-exe 一直 CodegenError，verify/bench 用的是
  2026-12-15 23:29 的旧二进制。此事如实更正前两段结论：
  memchr/预扫的差分与八格数字不成立，作废。
- 本段修复 scan_lines 两处 PTR_SCAN_U8 物化参数，build-exe
  恢复成功（sagrep 736648 B，2026-12-16 04:05）。

## 改动
- scan_file：pattern 1..=4096 字节时窗口 = 整文件
  （cap = total），一次拷贝、无窗口推进/overlap、小文件
  跳过 64KiB 预填；其余（空 pattern / >4096）走 64KiB 窗口。
  icase 同样整文件（修长行分片打印截断：-in long 差分曾红）。
- 删除死代码 Horspool 跳表构建（skipt 无读者）。
- 直接 registry ptr 扫描未落地：ptr 参数 helper 与 cast
  宏参在 cb-seg94 codegen 失败；整文件窗口达到同等可测效果
  （一次 memcpy + memchr 行扫描），残差为整文件一次拷贝。

## 验证
- crossprobe / stdinprobe 全过；verify_esa.py 24/24 fails=0
  （新二进制，2026-12-16 04:05）。
- 八格同窗 repeats 15：见下（load 一并报）。
- 八格（load before 8.33/6.77/5.69，after 约 2.05/3.78/4.79，
  repeats 15，sagrep/rg）：low 33.67×（4013ms）、high 6.91×
  （4907ms）、high-c 7.37×（2303ms）、high-i 5.75×（6408ms）、
  sci-r 9.12×（807ms）、small 29.19×（3086ms）、-l 29.57×
  （579ms）、--files 45.88×（477ms）。未超越 rg。
  与旧二进制数字不可比（旧数字是 pre-memchr 标量版在不同
  load 下测的，且前两段误报为 memchr 版）。
- 结论：memchr 行扫描在当前 codegen 下每行两次 PTR_SCAN_U8
  调用开销大于标量扫；整文件窗口消除了预填与窗口推进，
  但主项仍是逐行扫描本身。下一步若继续：整文件一次
  首字节 memchr 候选 + 行界定位，避免逐行双 memchr。
