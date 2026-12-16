# sajq 段一第 4 步小步 4（.. 递归 + 输入深度限）实施结果（muse 53354，放行前非卡点推进）

日期: 2026-12-14 17:5x CST，机器 25027
工作树: /media/vdb/xiaohuoji-work/bjq-50517/sajq-seg1/src（sajq.sla md5 75707130，前版 6e5b4f5d，备份 sajq.sla.bak-step4rec）
入仓副本已同步: /media/vdb/xiaohuoji-work/sci-sajq-53354/demos/bjq（分支 sajq-seg1-53354 HEAD bcc5e45，demos/bjq 现 20 文件，含本文件与 step4-recurse-probes.py；py_compile 通过）

## GT 语义钉死（bjq 主 GT，现场探针产出期望）

- .. 为 term 级递归：前序产出自身，再按序产出每个子值的递归（数组按下标序、对象按对序；重复键输入先按既有规则去重）。
- .. 可接后缀段（..[]、..[0]、..[1:2]，含空白变体 .. [0]、.. .a）与 term 级 ?（..?、..??、.. ?）；..?.a 拒绝（term 级 ? 终止后缀链，与小步 3 口径一致）。
- .a..、..a、...、....、. ..、.. ..、.[].. 全部编译拒绝 rc3（.. 只能作 term 起头，不能作路径续段）。
- .[..] 以 bjq 为准：.. 作下标生成器，首值即原数组导致应用错误、整段零产出 rc5；jq 此格分歧（GTDIV）。.[..:2]、.[:..] 同为 rc5 零产出。slice 探针旧 DIFF（.[..] rc 类别差）由此消除。
- 输入深度：bjq 容器嵌套上限 128（129 个容器即解析错误 rc5，空容器与混合嵌套同计）；jq 数组上限 256、对象 128（GTDIV）。sajq 原上限 512，与主 GT 不符，本小步按 bjq 改为 128 容器入口拒绝。
- 查询嵌套：bjq 上限 64 层（100 层括号 rc3），jq 与 sajq 现行均接受 500 层。此为既有分歧、非 .. 引入，留作残差报 muse 裁定是否单开查询深度段。

## 实现

- AST 新增 kind 30 recurse；parse_term_atom 在 '.' 后紧跟 '.' 时消费 .. 返回 kind 30，其余 '.' 走 parse_path。既有 parse_term 后缀段与 term 级 ? 循环对 .. 自动生效，路径续段的 .. 拒绝由既有尾随文本检查自然产生。
- eval_recurse: 借 scratch 栈迭代前序（子值逆序入栈），JSON 深度不占调用栈；每次退出恢复 scratch 水位，对象构造等嵌套 scratch 使用者不受扰。
- parse_value: 容器入口处 depth>=128 即解析错误（err5），与 bjq 边界逐格对齐（128 接受、129 拒绝、混合嵌套 64 对=128 接受、65 对=130 拒绝）。

## 差分读数（四方 bjq 主 GT / jq 次 GT / sajq-llvm / sajq-asm，rc+stdout 逐字节）

- step4-recurse-probes 118 格: MATCH 115、MISSING 0、DIFF 3、双后端分歧 0（GT 分歧格 11）。
- DIFF 3 格全为既有非 .. 残差: ..+.. 与 ..+. 为 binop 生成器原子性 bjq/jq 系统性分歧（sajq 从段一验收的 jq 流式口径，已报 muse 裁定）；..|error 为 error 内建未实现（sajq rc3 对 GT rc5，属 if/try 小步面）。
- step4-gtprobes 42 格: MATCH 30（前 28，.. 两格转入）、MISSING 12（插值 5、if/try 7）、DIFF 0、双后端分歧 0。
- 回归: verify 71 格 0 FAIL；step4-opt-probes 280 格 MATCH 280；step4-slice-probes 89 格 nonmatch 0（旧 .[..] DIFF 消除）；op-probes 249 格 fails 4（均为已知 bjq/jq 分歧格 {a:1+2}、{a:.x//9}）；tier 234 格 MATCH 112、RC-DIFF 9 不变、双后端分歧 0（tier 集不含 .. 宣称格）。
- 构建: 双后端 RC=0（build-step4rec2-llvm.log / build-step4rec2-asm.log）。

## 自检（用户五项）

1. 差分对比: 全部期望由 bjq/jq 现场产出，逐格 rc+stdout 对照，未以作者预期为判据。
2. 三类反例: 静默接受猎杀覆盖 .a..、..a、...、....、.....、. ..、.. ..、.[]..、..?.a、未闭合括号/下标、尾随符号，全部 rc3 与 bjq 同拒；误译猎杀覆盖前序次序（深嵌套 60/128/300、对象对序、重复键）、后缀段应用错误流式（..[]、..[0] 部分产出后 rc5）、下标生成器原子性（.[..] 零产出）、..|.. 多重递归计数；误拒猎杀覆盖空白变体（.. [0]、.. .a、.. ?、.[ .. ]、制表换行包裹）。
3. 语料卫生: 探针期望全部 GT 现场产出；深度边界 127/128/129 与混合嵌套逐格由 bjq 现场钉死后才改 sajq 上限，无一格抄现行行为入基线。
4. Harness 在仓: step4-recurse-probes.py 已复制入 demos/bjq，随入仓四步一并提交（提交本身待放行）。
5. 宣称面清单: .. 宣称面（标量/数组/对象/深嵌套/后缀段/?/管道/逗号/select/length/not/构造/下标与切片生成器/编译拒绝面/输入深度边界）逐项有探针；step4 .. 两格转 MATCH。

## 残差与待裁定

- binop/select/neg/objcons 生成器错误原子性（同小步 3 残差，op249 以 bjq 复核 9 格），sajq 现行从 jq 流式口径，待 muse 裁定是否整体切换，本小步未翻转。
- error 内建未实现（..|error rc3 对 GT rc5），随 if/try 小步一并落地。
- 查询嵌套深度: bjq 上限 64 层、jq 与 sajq 现行接受 500 层，既有分歧，是否按 bjq 加查询深度限请 muse 裁定（需先钉死 bjq 的层数计数口径）。
- 第 4 步余小步: 字符串插值、if/try。
- 入仓四步（仓内双后端重建、verify71 与 op-probes249 复跑、提交推送、ls-remote 核验）仍待四线桌面放行（muse 53391）；demos/bjq 已同步至 20 文件，放行即串行执行并报提交号。
