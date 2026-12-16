# sajq bjq 原子口径切换 + NaN 口径 + 查询深度 64（muse 53448 / 53464）

日期: 2026-12-14 18:0x CST，机器 25027
工作树: /media/vdb/xiaohuoji-work/bjq-50517/sajq-seg1/src（sajq.sla md5 88d1c155，platform.c md5 a75f0c40）
入仓副本已同步: /media/vdb/xiaohuoji-work/sci-sajq-53354/demos/bjq（分支 sajq-seg1-53354 HEAD bcc5e45，含本文件与 step4-atomic-probes.py、step4-qdepth-probes.py；py_compile 通过）

## 原子模型（bjq 主 GT 现场钉死，120+ 格矩阵）

bjq 求值按构件分三类，错误分两类（槽 53 记 origin，槽 54/55 记 list1 partial 段）：
- 收集型构件（binop 操作数、select 条件、neg 操作数、objcons 值、and/or 操作数、alt 左项、下标/切片生成器、数组构造内项）：子生成器出错时整构件零产出（origin 2）。
- 应用错误（binop 组合、neg 应用）：已算出的结果进 partial 缓冲，构件对外零产出；只有紧贴的 ?（kind 29）释放 partial（origin 1）。
- 流式构件（逗号、管道右项、路径段、alt 的 truthy 保留）：出错前已产出的值照常提交；但管道左项出错时 origin 转 2（? 下整段丢弃，无 ? 时右项对左项已产出值照常应用并提交）。
- ? 规则：origin 1 时保留已提交产出并释放 partial；origin 2 时丢弃本 ? 内的全部产出。逗号左项出错后右项不再求值。
- and/or 保持逐左值短路（false and (1/0) 为 false），但布尔结果缓冲：任一侧生成器出错整段丢弃。

实现：eval_binop/eval_andor/neg 改为先收集操作数、结果缓冲进 list1、成功 transfer1 到输出、应用错误 partials_set；select/alt/objcons/arraycons/下标切片生成器出错走 err_collect；pipe 左错 origin 转 2 且丢弃 partial；objcons 改为先建入 list2 临时段、出错整段丢弃；kind 29 按 origin 分流。

## NaN 口径（op249 以 bjq 为 oracle 后浮现）

- 排序：NaN 低于一切数（含 -inf），NaN 与 NaN 同位（cmp=0）：platform.c num_cmp 改为双 NaN 返回 0。
- 相等：NaN 与一切不等（含自身，深度递归）：新增 values_equal（==/!= 与数组差集元素匹配改用之），与排序 cmp 分离。

## 查询深度 64（muse 53464）

- 计数上下文：括号、数组构造、对象构造、select、下标/切片括号段、一元负号；进入 +1、退出 -1，超过 64 编译拒绝 rc3。管道/逗号/binop/路径段链不计数。空构造同样计数（[[]…] 64 层可、65 拒）。兄弟上下文退出后计数复位。
- 实现：槽 56 qdepth，qdepth_enter/exit；bracket 段与 objcons 用 wrapper 包裹。

## 附带修复：点开头数字字面量

深度探针的 sub_nested 格暴露既有缺口：.0/.5/-.5 在双 GT 均为数字字面量，sajq 旧版编译拒绝。parse_number_literal 增加点开头分数分支，parse_term_atom 在 '.' 后跟数字时走数字字面量（.. 仍优先）。

## 差分读数（四方 bjq 主 GT / jq 次 GT / sajq-llvm / sajq-asm，rc+stdout 逐字节）

- step4-atomic-probes 139 格: MATCH 139、DIFF 0、双后端分歧 0（GT 分歧格 66，含 NaN 19 格）。
- step4-qdepth-probes 122 格: MATCH 122、DIFF 0、双后端分歧 0（GT 分歧格 47，jq 无深度限）。
- op-probes 249 格: oracle 按裁定切 bjq（精确 rc+stdout）fails 0；jq-oracle fails 22（11 格，均为 bjq/jq 分歧格，信息列）。
- 回归: verify 71 格 0 FAIL；step4-gtprobes MATCH 30、MISSING 12（插值 5、if/try 7）、DIFF 0；opt 280 全 MATCH；slice 89 nonmatch 0；recurse 118 格 MATCH 117、DIFF 1（..|error，error 内建未实现）；tier MATCH 112、RC-DIFF 9 不变。
- 构建: 双后端 RC=0（build-dotnum-llvm.log / build-dotnum-asm.log）。

## 自检（用户五项）

1. 差分对比: 原子矩阵与深度阈值全部由 bjq 现场探针钉死后实施，逐格 rc+stdout 对照 bjq。
2. 三类反例: 静默接受猎杀覆盖收集型构件在生成器错误下零产出（binop/select/neg/objcons/andor/alt/下标）、深度 65 层六类上下文全拒；误译猎杀覆盖 partial 释放边界（? 释放、管道/收集构件不释放、逗号传播 partial、管道左错 origin 转 2）、NaN 排序与相等分离、深度兄弟复位与链不计数；误拒猎杀覆盖短路 and/or、深度恰 64、点开头数字。
3. 语料卫生: 期望全部 GT 现场产出；op249 的 jq-oracle 旧 fails 20 逐格复核为 bjq/jq 分歧后才切 oracle，切换后 bjq_fails 0 且新浮现的 NaN 格按 bjq 修复而非改基线。
4. Harness 在仓: step4-atomic-probes.py、step4-qdepth-probes.py 与改 oracle 的 op-probes.py 已复制入 demos/bjq，随入仓四步一并提交（提交本身待放行）。
5. 宣称面清单: 原子面（binop/select/neg/objcons/andor/alt/pipe/comma/数组构造/下标段 × 生成器错误/应用错误 × 有无 ?）逐项有探针；深度面六类上下文各有 64/65 边界格；NaN 面排序六算子与深度相等有格。

## 残差

- error 内建未实现（recurse 探针 ..|error 1 格 DIFF），随 if/try 小步落地。
- 第 4 步余小步: 字符串插值、if/try。
- 入仓四步仍待四线桌面放行（muse 53391）；demos/bjq 已同步，放行即串行执行并报提交号。
