# RESULT-BDU-SADU-51163

机器 25027。sala 仓 /media/vdb/xiaohuoji-work/sala-sagrep-49267，分支 sadu-bdu-51163，目录 demos/bdu/。工作证据 /media/vdb/xiaohuoji-work/bdu-51163/。
结论：sadu（SA 语言 bdu 克隆）双后端（LLVM/asm）对 bdu 0.1.1 的差分验证全绿，verify fails=[]。代码提交 6beba95，文档收尾提交见文末。

## 最终读数（2026-12-13 15:14 轮，verify-run-1514.log）
- cells：161 identical，rc_diff=0，missing=0，stdout_diff=1（唯一差异 p1/help 程序身份文本，验收口径内）。
- select：fidelity 3988/3988（cells 2264/2264、tops 1640/1640、small 84/84），探针 10/10 PASS；GT combined 3769/3988（重建树 readdir 序工件，见残差）。
- counter：47/47。batch8 PASS。import fails=0。escape 24/24。
- 活体抽查（GT 二进制 vs sadu，crafted 树）：15 例 14 MATCH，1 例为已知嵌套 name 模式残差（下）。

## 选择语义（对 GT 活体差分定层，2026-12-13）
- size 模式：精确 top-t，序 (metric bytes desc, basename asc, walk index)；metric 默认 disk，-a/-b 时 apparent。
- count 模式：验收面（cells/counter/probe 活体）为精确 top-t，序 (items desc, basename asc, walk index)；items 全等的扁平合成语料另有残差（见残差节）。
- name 模式 dirs：t>=2 用模型 M（pin=basename 最小候选；rest 按 walk/readdir DFS 序做 3-way first-pivot quickselect；比较器 27 位表 [9,10,11,18,19,20,26]，键 (size, basename, 候选位置)；rest<=3 时顶层小 rest 回退）；t=1 为精确 size argmax（无 pin，活体 70/70，qsel 为 69/70）。
- name 模式 files/flat/paths：精确 path 升序前缀。
- ranked（text）dirs 候选集过滤：目录若有「深度范围内且通过过滤（min-bytes/depth）的子目录」且无直接非目录子项，则非候选（直接文件判定不限 min-bytes）；JSON dirs 与 flat 用全部目录为候选。
- 展示序：选中集按当前排序模式的比较器排序（size: bytes desc/name asc/walk index 等），与 GT 一致（含同名同大小文件的 walk 序）。

## 五项自检结果
1. 差分对照：sadu 双后端对录制 GT 输出逐格差分（cells 162 格，161 identical + 1 身份文本差异）；select 3988 格对 GT 录制集与 proto 双对照；counter 47 例对 GT 录制期望；另有活体 GT 二进制抽查 15 例。GT 自身过 cells harness 的天花板为 161+路径工件（已在 harness 做语料根路径 scrub，天花板 162/162），故 counter/cells 差异均可归因实现而非 harness。
2. 三类反例：counter 套件 47 例覆盖静默接受（坏选项/坏值须拒）、误译（选择集/展示序/字节口径）、误拒（合法边界须接受）；本轮另以 crafted 树探候选规则（pass-through 目录、sparse 目录、min-bytes 范围、depth 范围、apparent 口径、同名同大小 tie）14/15 与 GT 一致。
3. 语料卫生：正例期望全部来自 bdu 二进制录制（gt/ 下 probe-bdu.txt、probe2-bdu.txt、counter-gt.json、tops/small/distinct/exhaustive.json 等），未以 sadu 当前输出回填基线；small 集 GT 分差（68/84）经 proto 对录制序复算为 84/84，确认为重建树 readdir 序工件而非实现错误，口径已写入 README 与本文件。
4. harness 入仓：verify.py 及子验证器（cells-verify.py、select-verify.py、counter-verify.py、escape-verify.py、import-verify.py）、probe 脚本与 gt/ 录制集全部入仓 demos/bdu/；语料由 probe 脚本 --rebuild 重建，第三方可复现（build.py llvm/asm 后跑 verify.py）。
5. claim-surface：每项声明有探针——位表（tab_matches_bits）、pin 与 t=1 argmax（pin_size_nodup_random2000、活体 70/70）、小 rest 回退触发域（n=4,t=3 穷举普查 24576 例分歧 confined、fallback_small_gain_76_to_84）、候选规则（crafted 树 + minbytes-10k 格 + depth 格）、三模式选择（cells flat/top3/json/paths/opt-eq 格 + counter mt-* 格）、展示 tie 序（crafted ties 例）。

## 残差（如实记录）
- 嵌套树 name 模式小 t 的 dirs 选择与 GT 可分歧：GT 嵌套候选序/pin 与扁平语料模型 M 不同（counter 录制集 name t2={d3,n}、t3={d3,imports,n} 与 namemin pin 不符；本轮 crafted 嵌套树 t3 GT={d1,d2,n} vs sadu={d1,d3,n}）。扁平语料（验收面）精确一致；counter 套件无嵌套小 t name dirs 格，故验收不受影响。按既定裁定实现模型 M，残差留档。
- select 的 GT combined 3769/3988 为重建树 readdir 序工件（录制序与活体序不同）；fidelity 口径（sadu vs proto 同序）3988/3988。
- count 模式 items 全等扁平合成语料：本轮活体采集 1510 格中精确前缀与 GT 一致 719 格，余格 GT 选择与精确前缀分歧（tie 机制未完全定层）；验收面 cells sort-count、counter、probe 活体均全绿，残差留档。
- p1/help 唯一 stdout 差异为程序身份文本（bdu vs sadu 帮助文本），验收口径内。

## 证据路径
- 验证日志：demos/bdu/verify-run-1514.log；构建日志 build-llvm-1514.log、build-asm-1514.log。
- 性能（bench.txt，load 约 10.5，同窗交错）：default sadu-llvm 4.17x / sadu-asm 16.27x vs bdu，json 5.36x/27.95x，du 1.09x/1.29x，tree 3.97x/59.60x，export 2.67x/8.09x，follow-L 2.22x/7.53x，六格 out_eq 全 True。
- 模型证据：/media/vdb/xiaohuoji-work/bdu-51163/（sadu-spec-51163.md、sadu_census.py 与 sadu-census-1312.log、sadu_stress.py、sadu_oracle_check.py）。
- 仓内：demos/bdu/README.md（语义与残差）、demos/bdu/gt/（GT 录制集）。

## 提交
- 分支 sadu-bdu-51163，代码提交 6beba95（40 文件，sadu.sla 与 harness/gt 入仓），文档收尾提交（RESULT.md/.gitignore/bench.txt）紧随其后；推送后 ls-remote 复核远端头与本地头一致。
- 后续：bawk 51267、Blood 51268。
