# RESULT-SAJQ-ASMOPT-57385 sajq asm 候选 1+2+3 实施

机器 25027，树 /media/vdb/xiaohuoji-work/sci-sajq-53354（分支 sajq-seg1-53354，基线 dd163cb / main bc61b4e）。
二进制：sajq（llvm）327a2b0e、sajq-asm 77cfa568、bjq（/media/vdb/xiaohuoji-work/bjq-50517/bin/bjq）、修前 sajq-asm-prev-57385（28631282）。
机器 load 12-25（共享机），计时均为同窗交错轮转 min 读数，跨窗绝对值不可比，结论只用同窗比值。

## 实施（sort_pair_idx 一函数 + 两调用方扩容）

1. 热循环内联访存：基址 hoist（scratch 1140854784 / pairs 402657280 / strs 603983872），LOAD64_AT/STORE64_AT 直访替代 ld64/scratch_get/sd64 调用；归并头缓存（pa/pb 及其 span 只在该侧推进时重载），消除每比较 4 次 ld64 重取。
2. 前缀 u64 快比（定价原文预计算口径）：排序前每 pair 前 8 字节大端 u64（不足补 0）预计算入 pfx scratch 区；前缀不等即定序，相等回落 str_cmp_span。补 0 与真实 NUL 的歧义只出现在前缀相等情形，由回落保证正确（探针覆盖）。首版曾每趟重算前缀（checkpoint b5542a9），对照收益低于推算后改预计算为终版。
3. ping-pong 双缓冲：每趟交换 src/dst，省整趟回写；趟数为奇时结果在 tmp，末尾一次拷贝回 idx_base。
调用方扩容：eval_keys scratch 3pc（idx/tmp/pfx），cmp_values 对象帧 3xc+3yc。稳定性不变（左路胜，c<=0 取左）。

## 门禁（终版二进制）

- probes-57385.py：162 格 0 FAIL。对 bjq 差分双后端，覆盖 pc 扫 0,1,2,3,4,5,7,8,9,15,16,17,31,32,33,64,100（ping-pong 趟数奇偶两侧）、NUL 键与补零歧义、8 字节边界与 9 字节共享前缀、32 字符公共前缀、空键与前缀关系键、unicode 键、重复键稳定性、对象排序 sort/min/max（cmp_values 路径）。
- keys-probe-57215.py：37 格 0 FAIL。verify.py：71 格 0 FAIL。双后端构建 rc=0（build2-57385-llvm.log / build2-57385-asm.log）。

## 八格同窗（bench-57385.py，终版，日志 bench2-57385.log）

| 格 | llvm | asm | bjq | llvm/bjq | asm/bjq | 输出一致 |
|---|---|---|---|---|---|---|
| identity-arr200k | 0.2274 | 0.9034 | 0.0988 | 2.301 | 9.142 | 是 |
| add-arr200k | 0.1193 | 0.7957 | 0.0948 | 1.259 | 8.398 | 是 |
| map-select | 0.4279 | 6.9153 | 1.2143 | 0.352 | 5.695 | 是 |
| sort-arr | 0.7116 | 13.1800 | 0.5979 | 1.190 | 22.045 | 是 |
| keys-obj50k | 0.1035 | 0.6762 | 0.1062 | 0.975 | 6.369 | 是 |
| tojson-deep | 0.0038 | 0.0046 | 0.0048 | 0.792 | 0.967 | 是 |
| str-ops | 0.0203 | 0.3780 | 0.0138 | 1.479 | 27.479 | 是 |
| groupby | 2.3097 | 27.7854 | 3.0900 | 0.747 | 8.992 | 是 |

（窗口负载高，identity 等格的跨段绝对值波动大；keys 格为本段目标格。）

## keys 新旧对照（keys-confirm-57385.py，交错 min-of-7，日志 keys-confirm2-57385.log）

| 格 | prev-asm | new-asm | new/prev | new/bjq | 输出一致 |
|---|---|---|---|---|---|
| keys\|length 50k numorder | 0.7078 | 0.3949 | 0.558 | 4.17 | 是 |
| keys\|length 50k shuffled | 1.0055 | 0.5107 | 0.508 | 4.89 | 是 |
| keys\|length 50k commonprefix | 1.4015 | 1.1091 | 0.791 | 5.46 | 是 |
| keys\|length 100k shuffled | 2.1968 | 1.1953 | 0.544 | 2.98 | 是 |
| keys 50k numorder | 0.8909 | 0.5134 | 0.576 | 5.60 | 是 |
| keys_unsorted\|length 50k shuffled | 0.2922 | 0.2146 | 0.735 | 2.25 | 是 |

排序段拆解（shuffled 50k，keys|length 减 keys_unsorted|length）：prev 0.7133，new 0.2961，排序段降 58.5%，落在 57326 组合推算区间（排序段降 50-65%）。对 bjq 比率对照定价窗：50k numorder 8.8 降至 4.17（推算 5.0-5.9，实测优于推算）；100k shuffled 5.6 降至 2.98（推算 3.1-3.5）。commonprefix 降 21%：预计算去除了每趟重算税，但前缀全等仍全额回落字节比较，残差归候选 6（字节基数）射程。keys_unsorted 格 new/prev 0.735 为负载噪声（该格不走排序，两二进制同码路径），不作收益声称。

## 残差登记

- 解析地板成 keys 下一残差：keys_unsorted|length asm/bjq 2.25，57326 测解析段 asm 约 llvm 5 倍，本段未动。
- sort-arr asm/bjq 22.0 与 groupby 9.0 走通用 cmp_values 排序而非 sort_pair_idx，本段未动，维持 57326 登记口径（通用 sort 引擎计价）。
- commonprefix 类长共享前缀键的比较成本（回落全扫描）未消，候选 6 待 muse 裁定。

## Hark 五项自检

1. 差分对照：探针 162 格、keys 探针 37 格、verify 71 格、八格与 keys 对照全部对 live bjq 逐字比对（rc 与 stdout），out_eq 全 True；计时结论只取输出等格。
2. 三类反例：静默接受——前缀快比只在前缀不等时定序，NUL/补零歧义格（a、a\0、a\0b、\0、8 字节边界）全走回落且与 bjq 一致；错译——pc 奇偶趟数两侧（ping-pong 末拷贝分支）、重复键稳定性、对象 sort/min/max 的 cmp_values 扩容路径均有探针；误拒——全探针 rc 与 bjq 一致，100k 格 rc=0。
3. 语料卫生：期望全部来自 live bjq 同窗运行，未抄当前行为；负载噪声以交错轮转加两窗复测控制，首窗 commonprefix 1.16 的回退读数经复测证伪（1.00），已弃用。
4. harness 入仓：probes-57385.py、keys-confirm-57385.py、bench-57385.py、bench-57385b.py 随本段提交入 demos/bjq/，可第三方复跑。
5. 声称面探针：声称排序段降 58.5%——keys 与 keys_unsorted 两格同窗可证伪；声称对 bjq 比率 4.17/2.98——keys-confirm2 日志可复跑；声称语义不变——162+37+71 三套差分门禁；未声称解析段与通用 sort 有收益。
