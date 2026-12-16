# sajq 段一第 4 步小步 3（? 后缀 + 后缀段 + sub/slice 原子化）实施结果（muse 53354，放行前非卡点推进）

日期: 2026-12-14 17:4x CST，机器 25027
工作树: /media/vdb/xiaohuoji-work/bjq-50517/sajq-seg1/src（sajq.sla md5 6e5b4f5d，前版 8f377077，备份 sajq.sla.bak-step4opt）
入仓副本已同步: /media/vdb/xiaohuoji-work/sci-sajq-53354/demos/bjq（分支 sajq-seg1-53354 HEAD bcc5e45，demos/bjq 现 18 文件，含本文件与 step4-opt-probes.py；py_compile 通过）

## GT 语义钉死（bjq 主 GT，280 格探针现场产出期望）

- seg 级 ?: 每个路径段至多一个相邻 ?，抑制该段自身的应用错误（错型字段/下标/迭代/切片界类型），逐值跳过出错的下标值或切片组合；下游段错误不抑制（.a?.b 对 {"a":5} rc5）；下标/切片界表达式自身的求值错误不抑制（.[1/0]?、.[1/0:2]? 均 rc5）。
- term 级 ?: 括号/字面量/构造/length/not/select 后的 ? 包装整项，流式保留出错前已产出的值（(7,1/0)? 得 7，(.[]|.a)? 对 [{a:1},5,{a:3}] 只得 1）；term 级 ? 终止后缀链（(.a)?[0]、[1,2]?[0] 编译拒绝 rc3，与 bjq 同拒）。
- ?//: 等于 seg/term 级 ? 后接 //（.a.b?//7 对 5 rc5、.[1/0]?//7 rc5 证明非整左项包装），现有 parse_alt 在 ? 被消费后自然接续 //，无需新算子。
- 后缀段: 非路径项可接 [...]/ .ident / .[...] 后缀链（(.a)[0]、[1,2][0]、{a:1}.a、length[0]），段 ? 规则同路径段；路径续段允许前置空白（.a .b、.a [0] 均 rc0，旧版误拒已修）；裸点后相邻 . 是 .. 起头不作字段段（..a rc3）。
- sub/slice 原子性（bjq 与 jq 分歧，bjq 为准）: 下标表达式生成器出错或任一应用错误时该段零产出（.["a",true].c 得空 rc5，jq 得 1）；带 ? 时逐值跳过、保留其余产出；下游段错误仍流式（.["a","b"].c 得 1 rc5）。
- objcons 值语法对齐 bjq: alt 级表达式（接受二元/比较///一元，拒绝管道与逗号）；旧版管道式值语法对 bjq 是静默接受（{x: .a | .b} bjq rc3），已修。

## 实现

- AST 新增 kind 29 opt（a=inner）；seg kind +32 为带 ? 段（34/35/36/50/59/60）。
- parse_path: 段后单个相邻 ? 标 kind+32；续段前跳空白并支持 .[...]；裸点置 slot 46 标志。
- parse_term 重构为 parse_term_atom + 后缀链循环（段链以 pipe(node, path) 落地）+ term 级 ? 循环（kind 29 包装）。
- parse_value_filter 改为 parse_alt。
- eval_seg: opt 标志分派；字段/下标/迭代错型时 opt 返回空；seg_sub 与 seg_slice 改为结果缓冲后统一喂下游，表达式错误在处理前中止，应用错误非 opt 时丢弃缓冲、opt 时逐值跳过。
- eval kind 29: 求值内项后清 err 返回（已产出值保留）。

## 差分读数（四方 bjq 主 GT / jq 次 GT / sajq-llvm / sajq-asm，rc+stdout 逐字节）

- step4-opt-probes 280 格: MATCH 280、MISSING 0、DIFF 0、双后端分歧 0（GT 分歧格 69，全部以 bjq 为准通过）。
- step4-gtprobes 42 格: MATCH 28（前 23，opt 5 格全转）、MISSING 14（.. 2、插值 5、if/try 7）、DIFF 0、双后端分歧 0。
- 回归: verify 71 格 0 FAIL；step4-slice-probes 89 格 88 MATCH，1 DIFF 为已知 .[..] rc 类别差（待小步 4 .. 落地复验）；tier 234 格 MATCH 112（前 109，field-opt/iterate-opt/optional-err 三格转 MATCH）、MISSING 113、RC-DIFF 9 不变、双后端分歧 0。
- op-probes 249 格（jq 为 oracle 的段一验收口径）: fails 4，全部为 bjq/jq 分歧格 {a:1+2} 与 {a:.x//9}（jq rc3、bjq rc0，sajq 现从 bjq rc0 且 stdout 一致），非对主 GT 的回归。
- 构建: 双后端 RC=0（build-step4opt-llvm.log / build-step4opt-asm.log）。

## 自检（用户五项）

1. 差分对比: 全部期望由 bjq/jq 现场产出，逐格 rc+stdout 对照，未以作者预期为判据。
2. 三类反例: 静默接受猎杀覆盖 ? 位置非法（?、.?a、.a?b）、term 级 ? 后缀链（(.a)?[0]、[1,2]?[0]、{a:1}?.a）、双 ? 后续段（.a?? .b）、空白变体误拒（.a ?.b、.a ? .b bjq 同拒）、objcons 管道值（{x: .a | .b} bjq 同拒）；误译猎杀覆盖 seg/term 两级 ? 的抑制范围、?// 绑定、sub/slice 原子性与下游流式、后缀段链；误拒猎杀覆盖空白续段、. [0]、后缀段全组合。280 格三类全过。
3. 语料卫生: 探针期望全部 GT 现场产出，无一格抄现行行为入基线；op-probes 的 jq-oracle 4 格失败经 bjq 现场复核为 GT 分歧而非回归。
4. Harness 在仓: step4-opt-probes.py 已复制入 demos/bjq，随入仓四步一并提交（提交本身待放行）。
5. 宣称面清单: ? 宣称面（字段/下标/迭代/切片/表达式下标/括号项/字面量/构造/select/length/not/?//链/后缀段/objcons 值）逐项有探针；tier 三格 opt 宣称面全转 MATCH。

## 残差与待裁定

- binop/select/neg/objcons 的生成器错误原子性: bjq 同样原子（(1,2)+(10,"x")、select((.a,.b+1))、-(1,"a")、{v:(.a,.b+1)} 均零产出 rc5），sajq 现行从 jq 流式口径（段一 ops 验收口径，op-probes jq-oracle 下 fails=0 的来源）。以 bjq 为 oracle 复核 op249 有 9 格此类分歧（双后端 18 条）。此为段一已验收口径与 bjq 主 GT 的系统性分歧，是否整体切换原子口径请 muse 裁定，本小步未擅自翻转段一语义。
- .[..] rc 类别差（rc3 vs rc5）待小步 4（..）落地后复验；NaN 切片界残差同前。
- 第 4 步余小步: .. 递归、字符串插值、if/try。
- 入仓四步（仓内双后端重建、verify71 与 op-probes249 复跑、提交推送、ls-remote 核验）仍待四线桌面放行（muse 53391）；demos/bjq 已同步至 18 文件，放行即串行执行并报提交号。
