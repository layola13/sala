# RESULT-SAJQ-SER-55372 — sajq ser 族显式栈（muse 55372）

机器 25027，树 /media/vdb/xiaohuoji-work/sci-sajq-53354，分支 sajq-seg1-53354，
基头 f076bc3（print 显式栈 55286）。GT = bjq 0.1.1（/media/vdb/xiaohuoji-work/bjq-50517/bin/bjq）。

## 做法
ser 族（tojson/tostring/interp/@json 序列化路径）递归改显式栈：
补丁 ser-patch-55372.py 落盘于 demos/bjq/，双后端构建 RC=0，冒烟全过。

## 证据
- depth-gate 全量（/tmp/gate-ser.out，101 行）：GATE_DONE fails=4 residuals=0；
  4 fail 全为 GT 180s 超时格的双后端计数（print-obj-10000、plusmerge-deep-9000），
  ser 格全 MATCH，tojson-len-1000001 GUARD-RC5，walk/mod 守卫完好，无真回归。
- ser 探针修正版（ser-probe-55372.py，/tmp/ser-probe-rerun2.out）：
  SER_PROBE_DONE fails=2，34 格中 32 格通过类——arr 至 600000 全 MATCH；
  1000000 XBACKEND-EQ（GT 自崩 rc-11）；1000001 双后端 CAP-RC5；
  tostring/interp/atjson 50000 全 MATCH；obj2-2000、esckey-1000、keyorder、
  mix-5000、numdeep/strdeep/empty/emptyobj/bool/null-1000、wide、wideobj 全 MATCH；
  try-50000 MATCH；trycap 与 ser-recover 为 CAPTRY-OK（真恢复，GT 自崩）；
  ser-def-50000、roundtrip-100、nested-ser 全 MATCH。
  仅 2 格 GT 超时（tojson-obj-9000、tojson-obj-10000），sajq 双后端同输出。
- 隔离复测 v2（ser-isolated2-55372.py，GT 超时放宽 900s，/tmp/ser-isolated2.out）：
  - tojson-obj-9000 MATCH：GT 166.1s，sajq 双后端 0.0/0.2s，三方 sha ad94fd70d6147d4c，len 72004。
  - tojson-obj-10000 MATCH：GT 197.4s，三方 sha 7481e800a07c37d4，len 6（length 数字字节数）。
  - print-obj-10000 MATCH：GT 221.0s，三方 sha 2e9c03d16137e96b，len 60002（与 gate 记录的 sajq sha 一致）。
  - plusmerge-deep-9000 MATCH：GT 381.7s，三方 sha 26c9e0de023a14d3，len 6。
  ISOLATED2_DONE 四格全 MATCH。
  GT 慢在 reduce 建构：实测标度 1000:0.8s、2000:3.1s、3000:9.3s（约 n^2.7），非产品缺陷。
- 隔离复测 v1（ser-isolated-55372.py）：stdin 预建 9000/10000 深 obj 三方同 RC5
  （解析深度守卫一致），取不到序列化差分，仅作守卫一致性证据。
- jq 1.7 在 256 深截断 dump（range(1000) obj tojson|length=1561 而 GT/sajq=6001），
  不作深序列化 GT。
- verify（BJQ_BIN=/media/vdb/xiaohuoji-work/bjq-50517/bin/bjq，/tmp/verify-ser.out）：
  sajq-asm 71 cells 0 FAIL（58 PASS + 13 probe），FAIL 行 0。

## 五项自检（Hark 口径）
1. 差分对照：GT bjq 与 sajq llvm/asm 三方同查询逐字节比对（sha256 前 16 位 + len + rc）；
   GT 超时格以 900s 隔离复测取真 GT 读数，未以作者期望代判。
2. 反例三类：静默接受——cap 边界 1000001 双后端 RC5、trycap/ser-recover 真恢复格；
   误译——obj 键序（keyorder）、转义键（esckey-1000）、多键（obj2-2000）、wideobj 格；
   误拒——600000 深 arr、100000 深 obj、50000 深 tostring/interp 合法格必须 MATCH。
3. 语料卫生：期望由 GT 现跑判定；首跑 ser-recover 期望错误（GT/jq 同输出）已修正为
   括号式真恢复格 + roundtrip 100 深，未把当前行为抄进基线。
4. harness 在仓：ser-probe-55372.py、ser-isolated-55372.py、ser-isolated2-55372.py、
   depth-gate-54972.py、verify.py 均在 demos/bjq/，第三方可复跑。
5. claim 面清单：tojson arr/obj、tostring、interp、@json、cap 边界、try 恢复、
   def 内 ser、roundtrip、嵌套 ser 逐项有格。

## 残差
- GT 深 obj 格建构超时为 GT 侧成本，隔离复测已取证闭合。
- 显式栈余族（equal/cmp/contains/merge/mod_rec/eval_seg/walk/def）未在本段。
- EXPAND 暂停（用户 2026-12-12 决定）；safd E2BIG 待 muse 裁决。
