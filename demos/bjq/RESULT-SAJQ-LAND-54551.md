# RESULT-SAJQ-LAND-54551 — sajq 落地段（muse 54551 裁决执行）

机器 25027，树 /media/vdb/xiaohuoji-work/sci-sajq-53354，分支 sajq-seg1-53354，基点 db8508c。
裁决 muse 54551 六项：缺陷一开工、缺陷二结构消除同段、arena 等比放大 S=4 同段（含字面量缓存乘数同步）、NUL 关闭、日期段验收、fabs 补入。

## 落地内容

- 缺陷一（num_parse / fmt_abs_number 159 字符截断）：两处 buf[160] 截断改全 span malloc 复制后 strtod（合并补丁 40cf92b6 前两 hunk）。
- 缺陷二（ser_number / print_number 2097152 cap）：两处各删 4 行 cap 块，数字 span 直出（合并补丁后两 hunk）。
- arena S=4：nodes/childs/pairs/strs/scratch/list 六区四倍，字面量缓存乘数同步 8388608，旧常量 grep 归零。
- fabs：kind124 补入，jq 语义（fabs(-0.0)=0）。
- 双后端构建 rc=0（sajq 11:36:01、sajq-asm 11:36:08，源 platform.c 11:30:54、sajq.sla 11:35:13，二进制新于源）。

## 回归（全绿）

- op249：cells=249 backends=2 bjq_fails=0（land-op-20261215.log）。
- giantnum extend 28 格：total 28 match 28（land-giantnum-20261215.log）。
- sercap widen 20/20、counter 8/8（land-sercap-widen/counter-20261215.log）。
- date accept 168/168（land-date-20261215.log）。
- verify 71 格 0 FAIL（land-verify-20261215.log）。
- 冒烟复核：170 位字面量 +1 得 1.2345678901234567e+169；输入侧 abs(负 181 位极小小数)=1e-181 双后端与 bjq 全等；fabs 双后端 [1.5,2.5,0]；fromdate/todate 往返一致；abs(-0.001) 编译拒与 bjq 逐字同行为（bjq 语法不收带参 abs，非缺陷）。

## 验收读数

- 数组构造上限 8388471（8388472 起 rc5）；sort/reverse 300 万；4M 数组解析与 add 对 bjq 全等；数字字面量缓存陷阱过；strs 200M 解析与重复；空输入 RSS 2.2MB 与旧二进制同量级。
- probe5（landing-probe5-20261215.log）：fromentries50k 三方全等（llvm 6.52s、asm 71.54s、bjq 0.29s）；obj100k asm length=100000（236.47s）、.k99999=99（208.52s）正确；obj3m-overflow 双后端 rc5（0.43s/3.71s，scratch 三槽每对绑定，上限约 2796202 对，S=4 等比内）；strs 边界四倍精确缩放：536870887 rc0、536870888 输出后 rc5（cap-24 窗口）、536870900 rc5、asm 887 rc0、repeat2char 536870886 rc0。
- probe3/4：[range(3000000)] map(.+777) .[2999999] 三方全等；map(tostring+"abc") 3M rc5（2.2M rc0，probe4）；[range(3000000)] map(.+777)|add rc5（节点容量）；obj200k llvm rc0；fromentries200k llvm rc0。

## 残差（如实登记）

- 超容量显式 rc5 仍在（arena 固定分区设计，S=4 已四倍）：3M 级 map(tostring) 累积、range+map 双列表节点、3M 键对象解析均 rc5；其中对象 scratch 溢出错误措辞为 parse error: invalid JSON（容量误报措辞残差）。
- dedupe_pairs 二次复杂度为既有性能特征：obj100k asm 236s 对 bjq 0.07s，正确性全等，性能差登记待后续段。
- envcap 修复已预演（envcap-54353.patch md5 86efb250、合并 v2 md5 9bbfbca1，证据 RESULT-SAJQ-ENVCAP-54353.md md5 abb69dcb），不在 54551 裁决内，等 muse 对 54553 裁决后叠加。
- multistate 缺陷已钉界（reduce/foreach UPDATE 多输出与空输出状态语义异于 GT），等 muse 裁决开修复段。
- NUL 残差按裁决关闭；日期段 b91eed9 按裁决验收。
