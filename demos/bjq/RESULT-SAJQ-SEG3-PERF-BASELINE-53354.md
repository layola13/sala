# sajq 第三段性能段备料：同窗基线普查（待 muse 裁日期段或性能段）

机器 25027，树 /media/vdb/xiaohuoji-work/sci-sajq-53354，分支 sajq-seg1-53354。
二进制：demos/bjq/sajq（LLVM，02:03 构建）、demos/bjq/sajq-asm（asm，02:04 构建），
GT 为现跑 bjq（/media/vdb/xiaohuoji-work/bjq-50517/bin/bjq）。
Harness：demos/bjq/seg3-perf-baseline.py（md5 5ee9f07f），语料为确定性生成的
20000 行对象数组 JSON（3577579 字节）。口径：每格先验 rc=0 且三方 stdout
sha256 与长度逐格一致（out_equal），再同窗轮转顺序测 5 次取最小值。
原始读数 /tmp/seg3-perf-baseline2.out（md5 0a5e6ec5），窗口 load 0.56-1.38，
可用内存约 13G。

## 读数（秒，括号为相对 bjq 倍率）

| 格 | bjq | sajq-llvm | sajq-asm |
|---|---|---|---|
| identity | 0.211 | 0.286 (1.35x) | 2.605 (12.33x) |
| map-field | 0.391 | 0.104 (0.27x) | 1.604 (4.10x) |
| select-count | 0.028 | 0.086 (3.05x) | 1.784 (63.64x) |
| sort-by | 0.516 | 0.416 (0.81x) | 2.625 (5.09x) |
| group-by | 0.402 | 0.197 (0.49x) | 2.295 (5.71x) |
| reduce-sum | 0.785 | 0.105 (0.13x) | 1.686 (2.15x) |
| interp | 0.412 | 0.198 (0.48x) | 2.303 (5.59x) |
| recurse-count | 1.319 | 0.095 (0.07x) | 1.786 (1.35x) |
| keys-vals | 0.391 | 0.104 (0.27x) | 2.011 (5.14x) |
| arith | 0.498 | 0.102 (0.21x) | 1.913 (3.84x) |
| unique | 0.305 | 0.198 (0.65x) | 2.105 (6.91x) |
| minmax | 0.381 | 0.117 (0.31x) | 1.977 (5.19x) |

cells=12，out_mismatch=0；llvm_faster_cells=10/12，asm_faster_cells=0/12。

## 结论（性能段杠杆排序）

1. asm 后端每格有约 1.6-2.6 秒固定成本地板，与格内容无关（最轻的
   map-field 亦 1.604s），是性能段第一杠杆：先定位固定成本在进程启动、
   过滤器编译还是 JSON 解析路径。
2. LLVM 后端仅输两格：identity 1.35x（纯解析加打印路径慢于 bjq）；
   select-count 3.05x，但 bjq 该格 0.028s 远低于其自身 identity 的
   0.211s，疑为 bjq 流式计数不物化数组的优势格，sajq 若要追需
   length 对流式构造的短路，属结构性改动，单列待裁。
3. 其余 10 格 LLVM 已快于 bjq（0.07x-0.81x），性能段不应为追 bjq
   而动这些路径的语义。

## 五项自检

1. 差分对照：每格三方 stdout sha256 加长度加 rc 逐格比对，12/12 一致，
   计时只在输出一致的格上成立。
2. 反例狩猎：首跑发现 recurse-count 与 keys-vals 两格为双方一致的
   编译错误格（bjq 与 sajq 同 rc3 同措辞，numbers 非 bjq 内建、
   对象值管道需括号），属无性能意义的假格；已修正过滤器并在 harness
   加 rc!=0 告警后重跑，两格现为真格（recurse-count bjq 1.319s）。
   静默接受 0（错误格被显式抓出而非计入胜场）。
3. 语料卫生：语料由 harness 内确定性生成函数产出，不取自 sajq 当前
   行为；期望输出以现跑 bjq 为准。
4. Harness 入仓：seg3-perf-baseline.py 随本 checkpoint 提交入
   demos/bjq，第三方可复跑（需 BJQ 路径与双后端二进制）。
5. 认领面清单：12 格逐格列明过滤器与读数；未认领面（流式 length
   短路、asm 固定成本成因）明示为待定位，不冒充已测结论。

待裁：日期段开段（GT 已钉死 141 格加算法原型 143/143）或性能段先行
（本基线为开段读数，杠杆排序如上）。入仓推送待 53391，?// 与
safd E2BIG 待裁，EXPAND 暂停，均不变。
