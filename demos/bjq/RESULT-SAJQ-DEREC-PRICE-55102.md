# sajq derec 定价与 gate9 结果（55102 定价，55154 裁定）

日期：2026-12-15 21:3x CST，机器 25027，树 /media/vdb/xiaohuoji-work/sci-sajq-53354，分支 sajq-seg1-53354，基线 HEAD 3c2b7ce。

## gate9 终局（/tmp/depth-gate9-54972.out）
92/92 格，GATE_DONE fails=0 residuals=0。类分布：MATCH 52、GUARD-RC5(GT-accepts) 29、GUARD-RC5(GT-SLOW) 4、GUARD-TRY 4、REJECT-MATCH 3。expect 分布：match 43、guard 33、def 9、guardtry 4、reject 3。双后端（llvm/asm）类一致，无 FAIL 类。

## 帧成本探针（/tmp/costprobe.out，costprobe.py 十二形状二分 asm 崩溃界）
- 4095 仍正常：tail、nontail1、reduce3、deepexpr、strinterp
- SIGSEGV 首坏深度：big6=1895、big3=2863、arr=2992、obj=3448、nestedcall=3474、trywrap=3530
- pipechain=801 守卫 rc5 干净拒绝（双后端一致）
结论：崩溃界随帧内活值/帧成本标度。守卫段按静态帧成本加权计深，预算取最小崩溃积留裕量；fail-before/pass-after 探针覆盖 big6/big3/arr 4095 由崩溃转 rc5、简单 def 4095 不误拒。

## 自检（五项）
1. 差分对照：gate9 每格 GT（jq-1.7/bjq）与 llvm/asm 三方逐格对照，输出哈希比对，非作者预期裁决。
2. 反例三类：静默接受（guard 格须 rc5）、误译（MATCH 格哈希全等）、误拒（match 格 GT 接受且我方 rc0）均有探针格。
3. 语料卫生：expect 由 GT 行为定类，基线非抄当前行为（GUARD-RC5(GT-accepts) 格明示 GT 接受、我方守卫拒绝的残差类）。
4. harness 在仓：depth-gate-54972.py、derec-price-55102.py、derec-defprobe-55102.py 本次随提交入仓，可第三方复跑。
5. 声明面清单：定价文件逐族（print/ser/equal/cmp/contains/merge/mod_rec/eval_seg/walk/def）均有 gate9 对应格与探针。

## 下一步（muse 55154）
先帧成本守卫止崩，再按 print、ser、equal、cmp、contains、merge、mod_rec、eval_seg、walk、def 逐族显式栈，每族单独验收。
