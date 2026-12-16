# sajq 第三段性能备料三：分配与扫描切分、访问器内联原型、asm-opt 反例

机器 25027，树 /media/vdb/xiaohuoji-work/sci-sajq-53354，分支 sajq-seg1-53354。
原型目录 /media/vdb/xiaohuoji-work/sajq-inline-proto-53354。
Harness 一：demos/bjq/seg3-asm-alloc-scan.py（md5 8c9e3a4a），原始读数
/tmp/seg3-alloc-scan.out（md5 0b2ac454）；malloc 垫片 demos/bjq/mcount.c
（md5 5f3c4420）。Harness 二：seg3-inline-transform.py、seg3-inline-bench.py、
seg3-opt-bench.py（原型目录），原始读数 /tmp/seg3-inline-bench.out
（md5 7b10a578）、/tmp/seg3-opt-bench.out。工具链：SA_SLA 为 sa
0.1.8-1b7f57ba（产出 sajq.sa 与树内 md5 0dc2e464 一致），SA_NATIVE 为 sa
0.1.11-优化-5fc28121。GT 为现跑 bjq。窗口 load 0.98-1.48，可用内存约 12G。

## 一、分配与扫描切分（13 格，输出三方一致，mismatch 0）

线性拟合 time = a*bytes + b*values + c：
asm a=0.1334 微秒每字节、b=1.846 微秒每值；llvm a=0.0143、b=0.096。
两项 asm 均为 llvm 的 9 至 19 倍。残差：nulls/bools 格高估 32 至 36%
（廉价值低于平均 b），flat-objects 低估 37%（对象键路径另有成本）。

三条假设被实测证伪：
1. 分配计数：LD_PRELOAD 垫片在 ints-500k 格测得 asm 与 llvm 完全相同
   （malloc=6、realloc=6、累计请求 410984478 字节），六格皆同。
   上一报告的「每值构造统一开销（分配加标记加容器追加）」中分配一项不成立。
2. 容器追加二次方：ints 单数组缩放指数约 1.0（50k 至 500k），
   分块数组（5000x100）与单数组同速（1.5045 对 1.5079 秒）。
3. 系统调用：strace -c 显示 asm 系统调用总时 0.0056 秒，可忽略；
   perf stat 页错误两后端相同（6946 对 6941），asm 慢在用户态 CPU。

扫描本身慢：one-long-string-4M 格只有 1 个值，asm 0.6058 秒仍为
llvm 的 6.7 倍。perf cpu-clock 平面剖面（ints-500k，asm）：
st_get 18.68%、in_byte 14.89%、in_ptr 6.64%、sd64 4.62%、st_set 3.94%、
is_digit 约 5%。静态审计：asm 二进制含 st_get 调用指令 1072 条、
st_set 755 条、ld64 169 条、sd64 123 条；llvm 二进制四者皆 0（全内联）。
st_get 函数体仅 3 条操作（偏移加 LOAD64），in_byte 经 in_ptr 再经
st_get 三层嵌套调用逐字节执行。结论：杠杆一为 asm 后端不内联叶访问器，
解析状态驻内存且逐字节走函数调用链。

## 二、源码级内联原型（备料验证，未入主线源码）

变换脚本在 15 个热函数内内联：in_byte 改 AT_BYTE 缓存指针（28 处）、
is_digit/is_ws 改区间表达式（7 处）、st_get/st_set/ld64/sd64 改直读直写
（167 处）、buf 函数改 OFFSET_PTR（21 处）、scratch_get 改直读（4 处）。
正确性：bench 20 格合法格与 bjq 三方一致（mismatch 0），12 格错误格
与基线二进制 rc 加 stdout 加 stderr 逐字节相同（归一化程序名后）；
op-probes 249 格以内联二进制为 asm 后端复跑，bjq_fails=0
（jq_fails=22 为 bjq 与 jq 已知分歧面，原始读数 /tmp/op-inline.out）。

计时（min of 7，秒）：ints-500k-len 基线 1.4898 对内联 0.6867（2.17 倍，
仍为 llvm 7.86 倍）；ints 空过滤 2.14 倍；ws-padded 2.26 倍；
flat-objects-len 1.92 倍；floats 1.98 倍；strings-len 1.53 倍；
identity 格仅 1.27 至 1.63 倍（打印路径未动）。内联后剖面：st_get 降至
5.01%，in_byte 退出榜首；热点转为 node_new 8.04%、parse_number 碎片、
skip_ws 约 7%、scratch_push 约 3.5%，分布弥散。identity 剖面：
st_get 8.44%、ld64 6.00%、out_byte 5.01%、fputc 4.80%，打印逐字节
fputc 为第二杠杆的实测落点。

## 三、asm-opt 反例（后端缺陷）

--asm-opt=roundtrip 与 basic 两档在内联源与原始源上均启动段错误
（null 输入 rc=139，14 格全 mismatch rc=-11）。build.py 固定 off
不是疏忽。最小复现：sajq.sa 经 build-asm --asm-opt=basic 产出二进制
在任意输入上段错误。此为 asm 后端窥孔优化缺陷，建议单列后端段；
sajq 性能段维持 off，不以开优化档为杠杆。

## 四、杠杆排序二版

1. 源码内联二轮：skip_ws、node_new、scratch_push、strs_byte 在调用点
   内联；打印路径 out_byte 逐字节 fputc 改整段写出，node_get/ld64
   在打印与求值热函数内联。预期解析格再获约 1.5 至 2 倍，打印格更多。
2. 后端叶函数内联：asm 后端对小型叶函数做内联（与 LLVM 同口径），
   结构性修复，受益所有 sla 程序，规模大于源码轮次。
3. asm-opt 窥孔段错误修复（后端缺陷段，与 sajq 解耦）。
4. 求值路径 st_get（eval 函数 152 处访问器调用）为过滤器重格
   （mapfield 内联后仍为 llvm 21 倍）的后续杠杆。

## 五项自检

1. 差分对照：alloc-scan 13 格、inline-bench 20 格加 12 错误格、
   opt-bench 14 格，每格先验 rc 加 stdout sha256 加长度与 bjq 一致
   再计时；错误格以基线二进制逐字节为对照。计时仅在一致格成立。
2. 反例狩猎：分配、二次方追加、系统调用、asm-opt 快速收益四条假设
   均被专门探针证伪并记录；静默接受 0（段错误格以 rc=-11 显式捕获）。
3. 语料卫生：语料由 harness 内确定性生成，期望以现跑 bjq 为准，
   不取自 sajq 当前行为；错误格期望以基线二进制为准（变换保语义的
   对照面），并同时记录 bjq 的 rc。
4. Harness 入仓：seg3-asm-alloc-scan.py、mcount.c、seg3-inline-transform.py、
   seg3-inline-bench.py、seg3-opt-bench.py 随本 checkpoint 入 demos/bjq，
   第三方可复跑；原型二进制与变换后源码在原型目录，路径见文件头。
5. 认领面清单：分配、扫描、每值构造、容器追加、系统调用、访问器
   内联收益、打印路径、asm-opt 三档八面逐格列明；未认领面（内联二轮
   收益、后端内联规模）明示为预期与下一步，不冒充已测结论。

待裁不变：日期段开段（GT 钉死 141 格加原型 143/143）或性能段先行
（杠杆一已钉为访问器调用链，原型 2.17 倍实测，杠杆排序二版齐备）。
入仓推送待 53391，?// 与 safd E2BIG 待裁，EXPAND 暂停，均不变。
