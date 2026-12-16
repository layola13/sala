# RESULT-SAJQ-EQUAL-55515 — sajq equal 族显式栈（muse 55515）

机器 25027，树 /media/vdb/xiaohuoji-work/sci-sajq-53354，分支 sajq-seg1-53354，
基头 a862d2f（ser 显式栈 55372）。GT = bjq 0.1.1（/media/vdb/xiaohuoji-work/bjq-50517/bin/bjq）。

## 定价（equal-price-55515.py，/tmp/equal-price-55515.out）
- GT 深相等至 200000 正常（arr eq/neq rc0）；现行 sajq 双后端 5000 内 MATCH、
  9000 起守卫 rc5 误拒（slot106=8000，7900 true、8000 rc5 实测）。
- obj 深格 GT 建构 60s 超时（reduce 建构约 n^2.7，GT 侧成本）。

## 做法
- 补丁一 equal-patch-55515.py：values_equal 递归改显式栈——5 元帧
  （x, y, 子索引, 深度, 前帧）链于 slot123，深度 cap slot124=1000000
  （与 print slot104、ser slot105 同口径）；标量叶 scalar_equal 内联
  数值/字符串比较（自 cmp_values_rec 的 tx==3/tx==4 分支复制，含 NaN
  不等语义），equal 不再消耗 cmp 守卫预算 slot97/106。obj 键查找与
  旧版一致（found 线性扫 + obj_field 末匹配），arr/obj 计数先行判定。
- 补丁二 equal-patch2-55515.py：eval_binop kind22 原对 ==/!= 也无条件
  先调 cmp_values，其 8000 守卫在 equal 之前先爆（冒烟实测界 8000）；
  改为仅排序算子（op>=2）调 cmp，==/!= 直达 values_equal。
- 双后端构建 RC=0（/tmp/equal-build2-55515.log）。

## 证据
- 验收探针 equal-probe-55515.py（/tmp/equal-probe-55515.out）：43 格，
  41 格通过类——arr eq/neq 至 600000 与 1000000 全 MATCH（GT 同步 rc0）、
  1000001 CAP-RC5、trycap CAPTRY-OK、try-50000、obj 100/900 与键序、
  obj-neq-900、str/bool/null/空 arr/空 obj 深 50000、neq-op、arrdiff、
  index、wide 100000、wideobj 2000、dupkey、num-eq、scalar-mix、
  def 内 eq、嵌套 eq 全 MATCH；obj-eq-9000/50000 为 GT 180s 超时、
  sajq 双后端 rc0 输出一致类。仅 mixed-eq/neq-9000 两格 GT 超时被探针
  期望误设记 DIFF（sajq 双后端输出 true/false 正确），转隔离复测。
- 隔离复测 equal-isolated-55515.py（GT 900s，/tmp/equal-isolated-55515.out）：
  ISOLATED_DONE 四格全 MATCH——
  - obj-eq-9000：GT 347.4s，三方 sha a17fcf0a2f50e2d4，len 5；sajq 0.0/0.1s。
  - obj-neq-9000：GT 312.5s，三方 sha 2ed27c1421e6928d，len 6；sajq 0.0/0.2s。
  - mixed-eq-9000：GT 246.6s，三方 sha a17fcf0a2f50e2d4，len 5；sajq 0.1/0.4s。
  - mixed-neq-9000：GT 249.8s，三方 sha 2ed27c1421e6928d，len 6；sajq 0.1/0.4s。
  探针 mixed 两格期望误设由此闭合（真 GT 读数 MATCH）。
- depth-gate 全量（/tmp/gate-equal-55515.out，96 格）：GATE_DONE fails=6
  residuals=0。双后端 MATCH 69 格；GUARD-RC5(GT-accepts) 14 格
  （lt/contains 9000 与 50000、contains-obj-9000、sort/unique/bsearch
  deep-9000、walk-9000、pathchain-9000、update-path-4000、
  nest-pipe-5000/20000、chunked-pipe-5000——cmp/contains/walk/eval 余族）；
  GUARD-TRY 3 格、REJECT-MATCH 3 格、GUARD-RC5(GT-rejects) 2 格、
  GUARD-RC5(GT-SLOW) 2 格。equal 相关格 eq-100/7000/9000/50000、
  nest-def-eq-deep 全 MATCH（eq-9000/50000 由 GUARD-RC5 残差转 MATCH）。
  6 fail 全为 GT 180s 超时格双后端计数，无真回归：
  - print-obj-10000 ×2、plusmerge-deep-9000 ×2：GT 超时，sajq 双后端
    rc0 sha 互一致（2e9c03d16137e96b、26c9e0de023a14d3），与 ser 段
    隔离复测真 GT 读数（221.0s、381.7s MATCH）同 sha。
  - eq-obj-9000 ×2：GT 180s 窗口超时且 gate 期望为旧 guard 口径；
    隔离复测 347.4s MATCH 已闭合。gate 脚本该格与 nest-def-eq-deep
    期望已随本收口更新为 match（depth-gate-54972.py）。
- verify（BJQ_BIN 已设，/tmp/verify-equal-55515.out）：71 格 0 FAIL。
- checkpoint 14a88c717362def5739729f4524b6b4984b3a85f 已推并 ls-remote 回读；
  收口 commit 见本文件所在提交。

## 五项自检（Hark 口径）
1. 差分对照：GT bjq 与 sajq llvm/asm 三方同查询逐字节比对（sha256 前 16 位
   + len + rc）；GT 超时格以 900s 隔离复测取真 GT 读数，未以作者期望代判。
2. 反例三类：静默接受——cap 边界 1000001 双后端 RC5、trycap 真恢复格；
   误译——键序（obj-keyorder）、dupkey 末匹配、wideobj、num-eq
   （1==1.0、0==-0）、scalar-mix 跨类型格；误拒——1000000 深 arr、
   600000 深 eq/neq、wide 100000 合法格必须 MATCH。
3. 语料卫生：期望由 GT 现跑判定；mixed 两格首跑期望误设（GT 超时记 DIFF）
   已改隔离复测取真读数，未把当前行为抄进基线。
4. harness 在仓：equal-price-55515.py、equal-probe-55515.py、
   equal-isolated-55515.py、equal-patch-55515.py、equal-patch2-55515.py、
   depth-gate-54972.py、verify.py 均在 demos/bjq/，第三方可复跑。
5. claim 面清单：==/!= 深 arr/obj、键序、dupkey、数值/字符串/bool/null
   叶、空容器、宽 arr/obj、arrdiff、index、def 内 eq、try 恢复、cap
   边界逐项有格。

## 残差
- obj-eq-50000 GT 建构不可行（n^2.7 外推约 4.7 小时），以双后端一致 +
  精确长度为据，9000 格由隔离复测取真 GT 读数闭合。
- cmp 族仍走 slot106=8000 守卫（排序算子深比较 rc5，gate lt 格为证），
  下一族处理；contains/merge/mod_rec/eval_seg/walk/def 余族未在本段。
- EXPAND 暂停（用户 2026-12-12 决定）；safd E2BIG 待 muse 裁决。
