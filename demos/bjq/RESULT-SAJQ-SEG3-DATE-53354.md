# sajq 第三段日期段：四内建实现（53354，muse 54353 派单）

日期：2026-12-15（25027）。基线 buf9（checkpoint e30f995，采用判定见 RESULT-SAJQ-SEG3-BUF9-53354.md）。本段将 buf9 采用为 demos/bjq/sajq.sla 基线并在其上实现日期四内建。验收口径：141 格验收集（gtpin 87 + counter 54）+ EXTRA 22 + 实现期新增反例，全部以 bjq 实时输出为 ground truth。

## 实现

- 解析：裸内建块新增 fromdate / fromdateiso8601（kind 123，mode 0）与 todate / todateiso8601（kind 123，mode 1），span_eq_word/span_eq_word2 打包词比对。
- 求值：eval 路由 kind 123 至 eval_step5_zero，dispatch 至 date_node(st, val, mode)。
- date_node（SA snippet，167 行）：fromdate 解析 ISO8601 日期字符串（年月日时分秒、分数秒、Z 与 ±HH:MM 偏移、闰年与月长校验、纪元前后），todate 由秒数（f64）生成 ISO8601（负秒与分数秒、NaN/inf 守卫、范围上限 253402300799.999）。算法以独立抽验与 GT 零差后落码。
- 错误口径（platform.c 新增错误码）：66 = 非日期字符串（类型冠词+类型名 is not a date string）、67 = 非秒数（is not a number of seconds）、68 = 秒数超范围（the date's seconds are out of range）。错误消息内嵌原字符串的 NUL 与引号原样透传（反例格覆盖）。

补丁由 apply-date-patch.py 以五锚点唯一校验落盘（PATCH OK），snippet 与补丁脚本随本段入仓，可复现。

## 验收（五项自检）

- 差分对照：seg3-date-accept.py 168 格（gtpin+counter+extra+new，期望全部取自 bjq 实时输出），bjq vs sajq-LLVM vs sajq-asm 三方 rc/stdout/stderr（程序名归一）全等：cells=168 diff=0 match=168。
- 反例三类：静默接受——counter A/B/C 54 格畸形日期（月 13、日 32、时 25、缺 Z、偏移溢出等）与 wider 39 格未实现内建（strptime/dateadd/mktime 等，sajq 与 bjq/jq 同 rc=3 拒绝，39/39 MATCH）；误译——accept 含纪元边界、负秒、分数秒、偏移换算格逐字节等 GT；误拒——arity 格（fromdate(1) 等）、def 遮蔽与组合、双重应用、map 组合格全 MATCH。新增反例含 NaN/inf todate（(0*1e999)、1e999、1e308*10）、上限 253402300799.999、下限 -62135596800.1、NUL 嵌入错误消息。
- 语料卫生：期望输出一律运行期取自 bjq，未抄 sajq 当前行为；NEW 反例在实现前按 GT 语义设计。
- harness 入仓：seg3-date-accept.py、apply-date-patch.py、date-sa-snippet.txt、seg3-date-serdiff.py 入 demos/bjq；gtpin/counter/proto/wider 探针此前已入仓。
- claim 面清单：四内建各有正格与错误格探针；双后端一致性由 accept 三方比对与 serdiff par 门覆盖；无回归主张由下行覆盖。

## 无回归

- op249 双后端：bjq_fails=0（jq_fails=22 既有口径差）。
- verify 71 格：0 FAIL（13 probe cells）。
- serdiff 238 格（date-asm vs buf9-asm 回归门、date-asm vs bjq GT 门、date-llvm vs date-asm parity 门）：见 date-serdiff.log。
- 双后端构建 rc=0（build-date-llvm.log / build-date-asm.log，内存门 7226M 可用时启动）。

## 残差与待裁

- 巨数截断与 NUL 透传口径维持既有待裁状态，本段未改。
- buf9 残差（keys-tostring 窗间漂移、strs-tostring bench 单格）待低载复测，不阻塞本段。
- 入仓推送待 muse 53391 口径；本段按 54353 派单 commit+push+ls-remote。

证据：demos/bjq/{date-accept.log,date-wider2.log,date-verify3.log,date-op2.log,date-serdiff.log,build-date-llvm.log,build-date-asm.log}。
