# sajq 段一第 4 步小步 1+2（切片 + 表达式下标）实施结果（muse 53354，放行前非卡点推进）

日期: 2026-12-14 17:2x CST，机器 25027
工作树: /media/vdb/xiaohuoji-work/bjq-50517/sajq-seg1/src（sajq.sla md5 8f377077，前版 6e9774d4，备份 sajq.sla.bak-step4）
入仓副本已同步: /media/vdb/xiaohuoji-work/sci-sajq-53354/demos/bjq（分支 sajq-seg1-53354 HEAD bcc5e45，demos/bjq 现 16 文件，含本文件与两份 step4 harness；py_compile 通过）

## 实现

- AST 新增 kind 27 seg_slice（a=lo+1 或 0，b=hi+1 或 0，c=next+1）、kind 28 seg_sub（a=下标表达式，c=next+1）。
- parse_bracket_seg 重写：[] 迭代不变；冒号起头为缺 lo 切片；一般式先 parse_pipe 解析界/下标表达式，再以冒号分流切片与下标。.[1:2:3]、.[:]、.[::] 均编译拒绝 rc3（与 bjq 同拒）。
- 数字词法放宽：parse_number_literal 接受前导零（bjq 接受 007，含独立式与 007+1；print_number 本就剥前导零，输出 7）。
- seg_sub 求值：表达式对输入求值逐值分派——字符串走字段语义（对象取字段、null 得 null、余者 rc5），数字走下标语义（num_to_i64 向零截断、负下标回绕、越界得 null、null 得 null、余者 rc5），其他类型 rc5；生成器逐值产出。
- seg_slice 求值：先求 lo（错误传播、空生成器短路不求 hi），再求 hi，lo 外层 hi 内层笛卡尔；null 输入逐组合得 null（界表达式错误仍传播，界类型不查）；数组/字符串逐组合切片，余者 rc5。界解析：null 为缺省，数字 lo 向下取整、hi 向上取整（jq 同口径，探针钉死），负界回绕后钳制 [0,len]，非数字非 null 界 rc5。字符串按码点切片（UTF-8 前导字节计数）。

## 差分读数（四方 bjq 主 GT / jq 次 GT / sajq-llvm / sajq-asm，rc+stdout 逐字节）

- step4-gtprobes 42 格：MATCH 23（前 12）、MISSING 19（前 30）、DIFF 0、双后端分歧 0；切片 9/9 MATCH、表达式下标 5/5 MATCH；余 MISSING 为 ? 后缀 5、.. 2、插值 5、if/try 7。
- step4-slice-probes 89 格（反例猎杀：钳制/取整/生成器序/链式/码点/错误奇偶/静默接受）：88 MATCH，1 DIFF——.[..] bjq rc5 vs sajq rc3（双方皆拒，rc 类别差；.. 属小步 4，落地后下标表达式将接受 .. 并走运行时 rc5，预计自然消解，届时复验）。
- 回归：verify 71 格 0 FAIL；op-probes 249 格双后端 fails=0；tier 234 格 MATCH 109（前 107）、MISSING 116、RC-DIFF 9（不变）、双后端分歧 0。
- 构建：双后端 RC=0（build-step4b-llvm.log / build-step4b-asm.log）。

## 自检（用户五项）

1. 差分对比：全部期望由 bjq/jq 现场产出，逐格 rc+stdout 对照，未以作者预期为判据。
2. 三类反例：静默接受猎杀 17 格（.[1:2:3]、.[:]、.[1:2,]、.[1 2] 等）全同拒；误译猎杀覆盖取整/钳制/生成器序/码点/链式，初版抓出 2 处真缺陷并已修复（界取整误用向零截断→改 lo floor/hi ceil；cp_byte_off 在续字节处返回偏移→改仅前导字节处判定）；误拒猎杀覆盖空白变体、.[ 1 : 3 ]、.[- 1]、007 系。
3. 语料卫生：探针期望全部 GT 现场产出，无一格抄现行行为入基线。
4. Harness 在仓：step4-gtprobes.py 与 step4-slice-probes.py 已复制入 demos/bjq，随入仓四步一并提交（提交本身待放行）。
5. 宣称面清单：切片宣称面（负界/钳制/空区间/字符串/多字节/浮点界/null/表达式界/错型界/对象切片）与下标宣称面（字符串/数字/生成器/表达式/管道/截断/错型）逐项有探针。

## 残差与待办

- .[..] rc 类别差（rc3 vs rc5）待小步 4（..）落地后复验。
- NaN 界未探（JSON 输入不可达，(0/0) 在 sajq 为除零错误）；slice_bound 对 NaN 走 clamped trunc 得 0，未与 GT 对照，记残差。
- 第 4 步余小步：? 后缀、.. 递归、字符串插值、if/try（数组构造已全 MATCH 只需回归）。
- 入仓四步仍待四线桌面放行（muse 53391）：仓内双后端重建、verify71 与 op-probes249 复跑、提交推送、ls-remote 核验；放行即串行执行并报提交号。safd xchunk E2BIG 残差待落地裁定；EXPAND 暂停。
