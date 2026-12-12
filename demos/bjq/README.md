# sajq：Blood bjq 目标探针（asm JSON 过滤最小原型）

`sajq` 是对 Blood `bjq`（流式 jq，v0.1.1）的目标探针：先盘清 bjq 的规格面，再用 SA 的 SLA 前端写一个最小 JSON 过滤原型，分别经 LLVM 后端与 asm 后端构建，与 `bjq` 和 `jq` 做差分对拍与同窗性能对比。任务来源 muse 50517。

## bjq 规格面（blood-lang.org/bjq.md，2026-12-12 抓取）

- 定位：安全 Blood 写的流式 JSON 查询工具，零 unsafe、零 C；官方宣称 22.7 MB / 150k 记录 NDJSON 上比 jq 1.8.2 快 13–30×，`group_by` 3.9×，`-s length` 内存少 108×。
- 支持：`as $x`、`reduce`、`foreach`、`def`、赋值族 `= |= += -= *= /= //=`、`del`、`walk`、`@csv/@tsv/@json/@text/@base64/@uri/@html`、纯 Blood 正则（`test`/`match`/`capture`/`sub`/`gsub`/`scan`）、`group_by`、`sort_by`、`unique_by`、`transpose`、`combinations`；旗标 `-c -r --raw-output0 -j -S -s -R -n -e -M --unbuffered -f --arg --argjson --slurpfile --rawfile --args --jsonargs`。
- 限制：无 `paths`/`leaf_paths`/`getpath`/`setpath`、`input`/`inputs`、`env`/`$ENV`、`label`/`break`、`builtins`；无 `--stream`/`--seq`/`--tab`/`--indent`/`-a`/`-C`；严格 RFC 8259 UTF-8 输入；查询嵌套上限 64 层 / 512 容器；Linux 需 glibc 2.34+。

## sajq 原型子集

- 输入：JSON 值流（NDJSON 或空白分隔的多值），stdin 或文件参数。
- 过滤器：恒等 `.`、字段链 `.a.b`、字符串字段 `.["a"]`、下标 `.[n]`/`[-n]`、迭代 `.[]`、管道 `|`、逗号 `,`、括号、`select(路径 比较 字面量)` 与 `select(路径)`（比较 `== != > >= < <=`，跨类型按 jq 序）、对象构造 `{k: f, k}`、数组构造 `[f]`、`length`、字面量（数字/字符串/true/false/null）。
- 旗标：`-c` 紧凑输出（默认 2 空格美化）、`-r` 字符串裸输出。
- 语义对齐 jq：缺字段得 null、null 上取字段得 null、重复键后值胜出（首位保留）、数字按 decNumber 规则规范化打印、计算数按最短往返数字排版；退出码 0 成功、2 用法、3 过滤器编译错误、5 JSON 解析/运行时类型错误。

已知缺口（对 bjq 全规格面）：赋值族、`def`/`as`/`reduce`/`foreach`、正则族、`group_by`/`sort_by` 等内建函数、`@` 格式族、算术与字符串插值、切片 `.[a:b]`、可选运算符 `?`、递归下降 `..`，以及 `-s/-S/-n/-e/-j/-R/-f/--arg` 族旗标。

## 构建与复现

```sh
python3 build.py asm    # 或 llvm
python3 verify.py       # asm 版差分对拍（需 bjq 在 ../../bin 或改 verify.py 路径）
python3 verify.py --llvm
python3 bench.py        # 生成种子语料并四方同窗计时
```

工具链路径默认 25027 布局，可用 `SA_SLA`、`SA_NATIVE`、`CC` 覆盖。asm 构建固定 `--asm-opt=off`：默认 roundtrip 与 basic 两档窥孔优化会把本程序误编译到段错误（见 RESULT.md 的后端发现）。
