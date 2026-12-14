# sajq 层级测定（muse 53338，2026-12-14）

机器 25027，工作目录 /media/vdb/xiaohuoji-work/bjq-50517/sajq。
GT：bjq 0.1.1（/media/vdb/xiaohuoji-work/bjq-50517/bin/bjq）与 jq-1.7 同盒对照；期望每轮由 GT 现跑产生。

## 基线重钉

当前工具链双后端重建 RC=0（build-53338-llvm.log / build-53338-asm.log）。
原 verify.py 71 格双后端 0 FAIL（verify-53338-llvm.log / verify-53338-asm.log），与 50517 记录一致。

## 层级探针（tier-probes-sajq.py，234 格）

按 bjq 宣称面（bjq.md Features & Limits）逐项设格：核心过滤器、运算符、控制流、as/def/reduce/foreach、赋值族、内置函数、类型过滤器、数学、字符串、格式串、正则、bjq 明示不支持项、多值流、输入错误三类反例、旗标面。每格四方同跑（bjq/jq/sajq-llvm/sajq-asm），按 sajq 对 bjq 分类。

读数（双后端完全一致，后端分歧格 0）：

| 分类 | 格数 |
|---|---:|
| MATCH（rc/stdout/stderr 全对齐） | 81 |
| MISSING（sajq 报错、bjq 正常） | 142 |
| RC-DIFF（双方报错但 rc 不同） | 11 |
| SILENT-ACCEPT（sajq 接受、bjq 拒绝） | 0 |
| OUT-DIFF（stdout 不同） | 0 |

原始日志 tier-53338.log。

## 层级判定

sajq 当前是「正确但窄」的子集原型：已覆盖面（路径、管道、构造、select、length、数值规范化、输入严格性等 81 格）与 bjq 逐字节对齐，无静默接受、无误译；缺口全部是未实现面（142 格），集中在：

1. 顶层与通用位置的二元运算符（+ - * / %、比较、and/or、//、负号）——现仅 select 等局部上下文可用，".a + 2"、".a | type" 均 filter compile error（rc=3）。
2. 内置函数库大部（type/keys/has/map/sort/group_by/range/walk/entries 族/数学/字符串/格式串/正则全族）。
3. 语言构造（as/def/reduce/foreach/try/if、赋值族 = |= += …、del、切片、.. 递归、? 可选、字符串插值、数组构造 [.[] | …]）。
4. 旗标面（-j -S -s -R -n -e -M --raw-output0 --arg/--argjson/--args/--jsonargs/--slurpfile/--rawfile/-f/--unbuffered）。
5. RC-DIFF 11 格：error/div-zero 等运行时错误格 sajq 以编译错 rc=3 代替 GT 的 rc=5；-e false/null 格 sajq 未知旗标 rc=2 对 GT rc=1。随对应功能落地后自然对齐。

bjq 明示不支持项（paths/getpath/setpath/input/$ENV/label/builtins、--stream/--tab/--seq/-a/-C）探针格全部 MATCH（sajq 同样拒绝），无静默接受。

## 建议段序（待 muse 裁定）

仿 safd 口径：语义对齐段在前，性能段在后。

- 段一（语法骨架）：通用二元运算符与优先级、括号、负号、? 可选、切片、.. 递归、字符串插值、数组构造、if/try。验收：本探针 MISSING 相应格转 MATCH，71 格无回归。
- 段二（语言构造）：as（含解构）、def（含参数）、reduce/foreach、赋值族与 del、$__loc__ 等如 bjq 支持则含。
- 段三（内置函数库）：type/keys/map/sort 族/entries/walk/range/limit 族/数学/字符串/格式串。
- 段四（正则与旗标）：test/match/capture/sub/gsub/scan/splits（SA 侧正则能力先探）、旗标全族、-e rc 口径、stderr 措辞对齐。
- 段五（性能）：低载同窗 bench 复测（50517 读数高载污染：llvm 距 bjq 1.3–2.6 倍仅作参考），asm 后端差距与 asm-opt 误编译在当前工具链复核。

仓内化：sajq 入 sci 仓 demos/bjq 段分支，tier-probes-sajq.py 与 verify.py 随仓，harness 可第三方复现（自查五项口径）。

## 自查五项（本轮测定）

1. 差分对拍：234 格四方同跑，GT 现跑产生期望，不用 sajq 自身行为作判官。
2. 反例三类：静默接受格（前导零/尾逗号/裸控制/非法转义/孤代理/尾随垃圾/bjq 不支持项）全 MATCH 拒绝；误译格（重复键/数值规范化/跨类型比较）MATCH；误拒格（深嵌套 100/600、空输入、多值流）MATCH。
3. 语料卫生：期望输出全部 GT 现跑；正例先经 GT 判定（bjq=jq 标注列，234 格中分歧格以 bjq 为准）。
4. harness 仓内可复现：tier-probes-sajq.py 当前在工作目录，随段一入仓 demos/bjq。
5. 宣称面清单：bjq.md 每项宣称均有对应格（功能项 1–4 类、限制项逐项探针）。
