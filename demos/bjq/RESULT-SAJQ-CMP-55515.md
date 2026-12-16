# RESULT-SAJQ-CMP-55515 — sajq cmp/contains 族显式栈（muse 55515）

机器 25027，树 /media/vdb/xiaohuoji-work/sci-sajq-53354，分支 sajq-seg1-53354，
基头 bcb3dca（equal 显式栈收口）。GT = bjq 0.1.1（/media/vdb/xiaohuoji-work/bjq-50517/bin/bjq）。

## 定价（cmp-price-55515.py，/tmp/cmp-price-55515.out）
- GT 深比较（lt/sort/contains）至 50000 正常；现行 sajq 双后端 7900 内
MATCH、8000 起守卫 rc5 误拒（slot106=8000，equal 段 gate lt 格为证）。
- obj 深格 GT 建构为 n^2.7 量级（obj 9000 约 320s/格，GT 侧成本）。

## 做法
- 段二 checkpoint 713f483：cmp_values 递归改显式栈——帧链 slot125，
深度 cap slot126=1000000（与 print slot104、ser slot105、equal
slot124 同口径）；标量叶 scalar_cmp 自旧 cmp_values_rec 逐字复制；
冒烟 lt/sort/try/cap/nan 双后端一致，verify 71/71。
- 段三 checkpoint 52022fa：contains 在 cmp 显式栈基座上改显式栈
（contains-patch-55515.py），sajq.sla +449/-84 行（git diff --stat），
depth-gate 期望同步更新（cmp/contains 相关格转 match 口径）。
- 双后端构建 RC=0（/tmp/cmp-build3-55515.log）。

## 证据
- 验收探针 cmp-probe-55515.py（/tmp/cmp-probe2-55515.out）：76 格
fails=0 PROBE_RC=0——lt/gt/le/ge 深 arr 至 1000000、sort/unique/
min/max 深格、contains 深 arr/obj、obj 键序比较、try 恢复、cap
边界 1000001 RC5、NaN 序、跨类型序（null<bool<num<str<arr<obj）
全 MATCH（双后端与 GT 三方 sha 一致）。
- 隔离复测一 cmp-isolated-55515.py（GT 900s，/tmp/cmp-isolated-55515.out）：
ISOLATED_DONE ISO_RC=0 五格全 MATCH——
- obj-lt-eq-9000：GT 323.9s，三方 sha 2ed27c1421e6928d；sajq 双后端一致。
- obj-lt-leaf-9000：GT 313.1s，三方 sha a17fcf0a2f50e2d4；sajq 双后端一致。
- obj-keyord-lt-9000：GT 326.7s，三方 sha 2ed27c1421e6928d；sajq 双后端一致。
- contains-obj-9000：GT 325.5s，三方 sha a17fcf0a2f50e2d4；sajq 双后端一致。
- mixed-lt-9000：GT 270.1s，三方 sha 2ed27c1421e6928d；sajq 双后端一致。
- depth-gate 全量（/tmp/gate-cmp-55515.out，96 格）：GATE_DONE fails=10
residuals=0。双后端 MATCH 75 格、REJECT-MATCH 3 格；cmp/contains
相关格 lt-9000/50000、contains-9000/50000、contains-obj-9000、
eq-50000、sort-deep-9000、unique-deep-9000、arrdiff-deep-9000、
bsearch-deep-9000、indices-deep-9000、merge-deep-3000、
plusmerge-deep-3000、walkadd-5000、nest-def-walk 全 MATCH
（lt/contains 9000 与 50000 由 equal 段 GUARD-RC5 残差转 MATCH）。
10 fail = 5 个 DIFF 格 × 双后端，全为 GT 180s 窗口超时、sajq 双后端
rc0 输出互一致：
- print-obj-10000、tojson-obj-9000、eq-obj-9000、plusmerge-deep-9000、
recurse-len-9000（后者 gate 尾段新出）。
GUARD 13 格：GUARD-RC5(GT-accepts) 6 格（walk-9000、pathchain-9000、
update-path-4000、nest-pipe-5000、nest-pipe-20000、chunked-pipe-5000
——walk/eval 余族，GT 接受而 sajq rc5，如实报 muse 裁决口径）；
GUARD-RC5(GT-SLOW) 2 格（merge-deep-9000、walk-obj-9000，GT 超时）；
GUARD-RC5(GT-rejects) 2 格（print-1000001、tojson-len-1000001，
GT SIGSEGV 对 sajq rc5）；GUARD-TRY 3 格（walk-try-9000、
pathchain-try-9000、nest-try-walk-9000，try 真恢复为
recursion limit exceeded 字符串，GT 输出完整结构）。
- 隔离复测二 cmp-isolated2-55515.py（GT 900s，/tmp/cmp-isolated2-55515.out）：
gate 5 个 DIFF 格逐格取真 GT 读数。
- print-obj-10000-iso2：MATCH，GT 240.3s，三方 sha 2e9c03d16137e96b
len 60002，llvm 0.1s / asm 0.3s。
- tojson-obj-9000-iso2：MATCH，GT 180.4s，三方 sha 26c9e0de023a14d3
len 6，llvm 0.0s / asm 0.1s。
- eq-obj-9000-iso2：MATCH，GT 451.8s，三方 sha a17fcf0a2f50e2d4
len 5，llvm 0.1s / asm 0.2s。
- merge-deep-9000-iso2：GUARD-RC5，GT rc-9 于 740.1s 被杀（内存峰值期
GT RSS 约 7.2G、可用内存曾跌至 609MB，06:46-06:50 另有 27 侧/FRP
连接故障），llvm/asm rc5、空输出；GT 未干净接受或拒绝，归 GT-SLOW
类，口径待 muse 裁决，不记 GT-accepts。
- plusmerge-deep-9000-iso2：MATCH，GT 358.4s，三方 sha 26c9e0de023a14d3
len 6，llvm 0.0s / asm 0.2s。ISOLATED2_DONE，ISO2_RC=0。
（iso2 共 5 格：print/tojson/eq/merge-deep/plusmerge-deep；recurse-len-9000
不在 iso2 脚本内，转隔离复测三 cmp-isolated3-55515.py 取真 GT 读数，
并以 1200s 预算重试 merge-deep 区分超时与被杀。）

- verify（BJQ_BIN 已设，/tmp/verify-cmp2-55515.out）：71 格 0 FAIL VERIFY_RC=0。
- checkpoint 713f483 与 52022fa 已推并 ls-remote 回读
（远端头 52022faef2fb2c89ea6e3ef8e37aec95f2e44610）；收口 commit 见本文件所在提交。

## 五项自检（Hark 口径）
1. 差分对照：GT bjq 与 sajq llvm/asm 三方同查询逐字节比对（sha256 前 16 位
+ len + rc）；GT 180s 窗口超时格以 900s 隔离复测取真 GT 读数，
未以作者期望代判。
2. 反例三类：静默接受——cap 边界 1000001 双后端 RC5、trycap 真恢复格；
误译——obj 键序（obj-keyord-lt）、跨类型序、NaN 序、scalar 叶逐字
复制核对；误拒——1000000 深 lt、50000 深 contains/sort、9000 深
obj 合法格必须 MATCH。
3. 语料卫生：期望由 GT 现跑判定；gate 5 个 DIFF 格为 GT 窗口超时而非
行为差异，已转隔离复测二取真读数，未把当前行为抄进基线。
4. harness 在仓：cmp-price-55515.py、cmp-probe-55515.py、
cmp-isolated-55515.py、cmp-isolated2-55515.py、cmp-patch3-55515.py、
contains-patch-55515.py、depth-gate-54972.py、verify.py 均在
demos/bjq/，第三方可复跑。
5. claim 面清单：cmp 族（lt/gt/le/ge/sort/unique/min/max/bsearch/arrdiff/indices 深格）、
contains 深 arr/obj、obj 键序、跨类型序、NaN 序、try 恢复、cap 边界
均有探针（cmp-probe 76 格 + depth-gate 96 格）；未 claim 的 walk/eval
余族 GUARD 格如实列残差请 muse 裁决，未以 cmp 族通过冒充全 claim。

## 隔离复测三（cmp-isolated3-55515.py，/tmp/cmp-isolated3-55515.out）
- recurse-len-9000-iso3：GT rc-9 于 317.1s 被杀（高载窗 load54，
GT 900s 预算内被杀非超时），sajq 双后端 rc0 输出 9001 一致
（sha 1c9e778ee778ad10 len5，llvm 0.7s / asm 0.1s）；GT 在 27 当前
负载下无法完成该格，归 GT-SLOW 待 muse 裁决，不记行为 DIFF。
- merge-deep-9000-iso3：GUARD-RC5，GT rc-9 于 843.4s 再次被杀（1200s 预算内被杀，非超时），sajq 双后端 rc5 空输出；GT 在 27 当前负载下无法完成，归 GT-SLOW 待 muse 裁决。ISOLATED3_DONE。
