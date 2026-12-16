# sajq 第二段步7 CLI flags + stderr 全对齐（muse 53701）

机器 25027，树 /media/vdb/xiaohuoji-work/sci-sajq-53354，分支 sajq-seg1-53354。
地面真值 bjq 0.1.1（/media/vdb/xiaohuoji-work/bjq-50517/bin/bjq），期望全部现跑 bjq，不抄 sajq 行为。
源码 md5：sajq.sla bb1413b5、platform.c 065b9b15、platform.sai a8156f17；双后端二进制 02:03-02:04 CST 重建。

## 范围与 GT 钉死

GT 四轮探针 seg2-step7-gtprobes.py / gt2 / gt3 / gt4，钉死口径要点：

- CLI 面：-c/-r/-j/-S/-s/-R/-n/-e/-M/--raw-output0、--arg/--argjson/--slurpfile/--args/--jsonargs、-f 滤镜文件、--seq 不认领（bjq 拒绝同等拒绝）；-e 按最后输出真值定 rc（false/null 为 1、无输出为 4）；-n 不读输入；-s 全量 slurp 成数组；-R 逐行字符串、-Rs 整段字符串；--raw-output0 以 NUL 分隔且字符串原样输出。
- $ARGS.named 键序为命令行出现序（--arg/--argjson/--slurpfile 交错保序），重名保留首个；$ARGS.positional 收集 --args/--jsonargs 之后的位置参数，jsonargs 按 JSON 解析且失败报错。
- 输入流：JSON 字符串严格 UTF-8 校验（非法字节整格 parse error rc5 不输出）；标量后须跟分隔符（1x、true1 等整格报错）；流首 BOM 跳过（stdin/文件/slurp/argjson/slurpfile 一致）；空输入无输出 rc0（-e 为 4）。
- argv 全量 lossy UTF-8 解码（含文件路径）；-f 滤镜文件严格 UTF-8 校验；滤镜内字符串控制字节与孤代理按 bjq 口径 lossy 化。
- stderr 全面对齐 bjq（程序名归一后逐字一致）：usage/未知 flag、parse error、文件 open errno 措辞、运行时具体消息、约 28 类编译错误消息逐站点映射、raw0 的 NUL 终止错误行。
- 扫查补齐 bjq 有而 sajq 缺的五个内建 index/rindex/indices/bsearch/abs：bsearch 中点二分语义、indices 码点下标重叠匹配、abs 保十进制字面量（-0 与大指数钳制口径同 print_number）。
- 顺带修复：build_env 两段式（named pairs 与 positional childs 交错曾挂死）、空对象 pretty 打印多换行、-c 重复失效、slurpfile 超时挂起、字面量对象键编译错误、reduce 三参拒绝、1.e3 与 f() 空参、add 对象迭代、注释与路径字符串段若干格。

## 读数（最终二进制，双后端）

- seg2-step7-probes.py（md5 3c94ed16）：360 格 fails=0（rc 与 stdout 与 bjq 逐格一致），后端分歧 0；stderr_diffs=140 为程序名与顶层措辞计数口径，stderr 本体由下条矩阵逐字钉死。
- seg2-step7-stderr-probes.py（md5 06bd0648）：428 格 fails=0，rc、stdout 与程序名归一后的 stderr 三者逐格一致（编译矩阵约 300 格 + 运行时矩阵约 128 格，含五新内建的正例、类型错与边界格）。
- 全回归全绿（step7-regress2.log 与本轮首跑合并口径）：verify 71 格 0 FAIL、op 249、slice 89、opt 280、recurse 118、atomic 139、qdepth 122、interp 191、iftry 256、gtprobes 42、varsdefs 90、genctrl 392、core 424、assign 309、assign-extra 20、step5 655、step5-extra 94、step6 1170、step6-extra 114，后端分歧 0。
- tier 234 格：llvm MATCH 234、asm MATCH 234、backend-divergent 0。tier 认领面至此全 MATCH（步6 末为 218/14/2，步7 关闭剩余 16 格）。

## 五项自检

1. 差分对比：验收、stderr 矩阵与 tier 期望全部现跑 bjq 产生，sajq 双后端逐格比 rc/stdout（stderr 矩阵另比归一 stderr）。
2. 三类反例：静默接受（非法 UTF-8 字符串、标量后粘连字符、未知 flag、--seq、reduce 三参）均拒绝且 rc 对齐；误译（$ARGS.named 键序与重名、-e 无输出 rc4、bsearch 中点、indices 重叠匹配、BOM 跳过范围）逐格钉死；误拒（.5/5./1.e3 字面量、f() 空参、-f 滤镜、jsonargs 解析）均有正例格。
3. 语料卫生：GT 四轮只读 bjq 输出定口径，验收格期望现跑生成，未把 sajq 现行为抄入基线；run1 四类失败与 run2 两格失败均在 sajq 侧修复，未改语料迁就实现。
4. 仓内 harness：seg2-step7-gtprobes.py、gt2、gt3、gt4、seg2-step7-probes.py、seg2-step7-stderr-probes.py 均在 demos/bjq，可第三方复现（BJQ_BIN 可覆盖）。
5. 认领面清单：-c/-r/-j/-S/-s/-R/-n/-e/-M/--raw-output0、--arg/--argjson/--slurpfile/--args/--jsonargs、-f、$ARGS、index/rindex/indices/bsearch/abs 每项均有正例、错误格与组合格；--seq 明确不认领且有拒绝格。

## 残差与下一步

- tier 已全 MATCH，第二段（步1-7）认领面闭环。入仓推送仍待 53391 放行，本段仅本地 checkpoint 提交，未推。
- 其余待裁不变：?// 认领面、safd E2BIG、EXPAND 暂停。
- 下一段候选（待 muse 裁）：tier 之外扩面探针（bjq 未覆盖的 jq 面差分）、stderr 顶层措辞在旧 harness 计数口径下的归零复核、或 sajq 性能段。
