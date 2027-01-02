var TOC = [
 {
  "t": "入门指南",
  "f": null,
  "c": [
   {
    "t": "SA 与 SLA 概述",
    "f": "content/01_overview/01_sa_sla_overview.html",
    "c": []
   },
   {
    "t": "安装与构建",
    "f": "content/01_overview/02_install_build.html",
    "c": []
   },
   {
    "t": "快速上手：第一个 SLA 程序",
    "f": "content/01_overview/03_quick_start.html",
    "c": []
   },
   {
    "t": "工具链组成",
    "f": "content/01_overview/04_toolchain.html",
    "c": []
   },
   {
    "t": "项目与 workspace",
    "f": "content/01_overview/05_projects_workspace.html",
    "c": []
   },
   {
    "t": "scodex-mini：SLA 写成的 Codex 最小单元",
    "f": "content/01_overview/06_scodex_mini.html",
    "c": []
   },
   {
    "t": "CXU 前后端 SLA 重构就绪度审核",
    "f": "content/01_overview/07_cxu_readiness.html",
    "c": []
   },
   {
    "t": "CXU 完整 SLA 重构路线图",
    "f": "content/01_overview/08_cxu_rewrite_roadmap.html",
    "c": []
   },
   {
    "t": "sangx：自研 Web 服务器（nginx 重构）规划",
    "f": "content/01_overview/09_nginx_rebuild_roadmap.html",
    "c": []
   },
   {
    "t": "后台服务覆盖图：已有、立项与缺口",
    "f": "content/01_overview/10_backend_coverage.html",
    "c": []
   },
   {
    "t": "sardis（暂名）：Redis 重构规划",
    "f": "content/01_overview/11_sardis_roadmap.html",
    "c": []
   },
   {
    "t": "slaredis：SLA 版 Redis 的实现与性能瓶颈",
    "f": "content/01_overview/25_slaredis_impl.html",
    "c": []
   },
   {
    "t": "Haxe 编译后端：SA 作为 Haxe 的底层目标",
    "f": "content/01_overview/12_haxe_backend.html",
    "c": []
   },
   {
    "t": "goroutine 运行时：引入 sa_std 的设计讨论",
    "f": "content/01_overview/13_goroutine_runtime.html",
    "c": []
   },
   {
    "t": "cpp2sa 与 go2sa：两个新前端的立项讨论",
    "f": "content/01_overview/14_cpp2sa_go2sa.html",
    "c": []
   },
   {
    "t": "Go 生态候选语法与底层成套引入",
    "f": "content/01_overview/15_go_feature_candidates.html",
    "c": []
   },
   {
    "t": "Erlang 并发候选与 Verse 事务调研评估",
    "f": "content/01_overview/16_erlang_verse.html",
    "c": []
   },
   {
    "t": "Verse 游戏向吸纳与插件承载",
    "f": "content/01_overview/17_verse_game_profile.html",
    "c": []
   },
   {
    "t": "移动端转译：sla2swift 与 sla2kotlin",
    "f": "content/01_overview/18_mobile_transpile.html",
    "c": []
   },
   {
    "t": "支线研究与底层不足登记",
    "f": "content/01_overview/19_side_tracks_foundation_gaps.html",
    "c": []
   },
   {
    "t": "高考统一引擎「衡 · Heng」（生化核心演算先行）：开发计划",
    "f": "content/01_overview/20_biochem_education_language.html",
    "c": []
   },
   {
    "t": "SAX3D 3D 资产格式与 SLASL 着色器语言白皮书",
    "f": "content/01_overview/21_sax3d_whitepaper.html",
    "c": []
   },
   {
    "t": "静默失败面普查（2026-11-17）",
    "f": "content/01_overview/22_silent_surface.html",
    "c": []
   },
   {
    "t": "SLA 编译器：Zig 版与 Rust 版并行；封存的是 SAB（2026-12-05 更正）",
    "f": "content/01_overview/23_zig_seal_rust_mainline.html",
    "c": []
   },
   {
    "t": "SA-Py 蓝图：Python 语法、动态类型、零 GC（psa 编译器）",
    "f": "content/01_overview/24_sapy_blueprint.html",
    "c": []
   },
   {
    "t": "sagrep：用 SA/SLA 写的字面量搜索工具",
    "f": "content/01_overview/26_sagrep.html",
    "c": []
   }
  ]
 },
 {
  "t": "SLA 语言参考",
  "f": null,
  "c": [
   {
    "t": "词法与基础语法",
    "f": "content/02_sla_lang/01_lexical.html",
    "c": []
   },
   {
    "t": "类型系统",
    "f": "content/02_sla_lang/02_types.html",
    "c": []
   },
   {
    "t": "函数与控制流",
    "f": "content/02_sla_lang/03_functions.html",
    "c": []
   },
   {
    "t": "模式匹配",
    "f": "content/02_sla_lang/04_patterns.html",
    "c": []
   },
   {
    "t": "结构体与枚举",
    "f": "content/02_sla_lang/05_structs_enums.html",
    "c": []
   },
   {
    "t": "所有权与生命周期",
    "f": "content/02_sla_lang/06_ownership.html",
    "c": []
   },
   {
    "t": "模块与 @import",
    "f": "content/02_sla_lang/07_modules.html",
    "c": []
   },
   {
    "t": "扩展机制",
    "f": "content/02_sla_lang/08_extensions.html",
    "c": []
   },
   {
    "t": "async/await 现状",
    "f": "content/02_sla_lang/09_async.html",
    "c": []
   },
   {
    "t": "特性成熟度总表",
    "f": "content/02_sla_lang/10_maturity.html",
    "c": []
   },
   {
    "t": "反向可变性模型（新特性预览）",
    "f": "content/02_sla_lang/11_reversed_mutability.html",
    "c": []
   }
  ]
 },
 {
  "t": "与 Rust 对比",
  "f": null,
  "c": [
   {
    "t": "定位与设计哲学：SLA 不是 Rust 克隆",
    "f": "content/09_rust_compare/01_positioning.html",
    "c": []
   },
   {
    "t": "语法对照实测矩阵",
    "f": "content/09_rust_compare/02_syntax_matrix.html",
    "c": []
   },
   {
    "t": "所有权与借用：Referee 对比 borrow checker",
    "f": "content/09_rust_compare/03_ownership.html",
    "c": []
   },
   {
    "t": "宏与元编程对比",
    "f": "content/09_rust_compare/04_macros.html",
    "c": []
   },
   {
    "t": "标准库、错误处理与 async 对照",
    "f": "content/09_rust_compare/05_stdlib_errors_async.html",
    "c": []
   },
   {
    "t": "Rust 表层兼容性：哪些代码能原样解析",
    "f": "content/09_rust_compare/06_surface_compat.html",
    "c": []
   },
   {
    "t": "rosetta 对照集与 bc2sa 桥接生态",
    "f": "content/09_rust_compare/07_rosetta_bc2sa.html",
    "c": []
   },
   {
    "t": "从 Rust 迁移到 SLA：改写清单与场景选择",
    "f": "content/09_rust_compare/08_migration.html",
    "c": []
   },
   {
    "t": "SLA vs Rust vs Go 性能实测（native / WASM / 编译 / 网络）",
    "f": "content/09_rust_compare/09_performance.html",
    "c": []
   },
   {
    "t": "Rust std × sa_std 表面普查与缺口表",
    "f": "content/09_rust_compare/10_std_census.html",
    "c": []
   },
   {
    "t": "&mut 仅限 SLA：SA 层读写由 Referee 判定",
    "f": "content/09_rust_compare/11_mut_borrow_compare.html",
    "c": []
   }
  ]
 },
 {
  "t": "给 Rust 程序员的 SLA 入门",
  "f": null,
  "c": [
   {
    "t": "变量、函数与结构体：第一个 SLA 程序",
    "f": "content/17_rust_beginners/01_basics.html",
    "c": []
   },
   {
    "t": "所有权：移动与借用",
    "f": "content/17_rust_beginners/02_ownership.html",
    "c": []
   },
   {
    "t": "Copy、Clone 与 @derive：四个问题的实测答案",
    "f": "content/17_rust_beginners/03_copy_clone_derive.html",
    "c": []
   },
   {
    "t": "枚举、Trait 与泛型",
    "f": "content/17_rust_beginners/04_enums_traits_generics.html",
    "c": []
   },
   {
    "t": "错误处理、闭包与宏",
    "f": "content/17_rust_beginners/05_errors_closures_macros.html",
    "c": []
   },
   {
    "t": "并发：go、通道与共享状态",
    "f": "content/17_rust_beginners/06_concurrency.html",
    "c": []
   },
   {
    "t": "模块与异步",
    "f": "content/17_rust_beginners/07_modules_async.html",
    "c": []
   },
   {
    "t": "工程专题：编译、内存、FFI、数据库与网络",
    "f": "content/17_rust_beginners/08_engineering.html",
    "c": []
   },
   {
    "t": "学习清单",
    "f": "content/17_rust_beginners/09_checklist.html",
    "c": []
   }
  ]
 },
 {
  "t": "从 Python（psa）到 SLA 对照实现",
  "f": null,
  "c": [
   {
    "t": "注释、变量、数字与 print 输出",
    "f": "content/18_py_to_sla/01_basics.html",
    "c": []
   },
   {
    "t": "字符串与 f-string",
    "f": "content/18_py_to_sla/02_strings.html",
    "c": []
   },
   {
    "t": "布尔、条件与循环",
    "f": "content/18_py_to_sla/03_control_flow.html",
    "c": []
   },
   {
    "t": "函数与元组",
    "f": "content/18_py_to_sla/04_functions_tuples.html",
    "c": []
   },
   {
    "t": "列表、字典、集合、索引、切片与推导式",
    "f": "content/18_py_to_sla/05_collections.html",
    "c": []
   },
   {
    "t": "类、异常与 None",
    "f": "content/18_py_to_sla/06_classes_errors_none.html",
    "c": []
   },
   {
    "t": "模块与完整覆盖矩阵",
    "f": "content/18_py_to_sla/07_modules_matrix.html",
    "c": []
   },
   {
    "t": "所有权与内存安全",
    "f": "content/18_py_to_sla/08_ownership_safety.html",
    "c": []
   }
  ]
 },
 {
  "t": "认识 psa",
  "f": null,
  "c": [
   {
    "t": "psa 是什么",
    "f": "content/19_psa_intro/01_what_is_psa.html",
    "c": []
   },
   {
    "t": "psa 的语义立场",
    "f": "content/19_psa_intro/02_semantic_stance.html",
    "c": []
   },
   {
    "t": "分层架构：从 psa 到 SA",
    "f": "content/19_psa_intro/03_layers.html",
    "c": []
   },
   {
    "t": "一个语言，两种写法",
    "f": "content/19_psa_intro/04_two_styles.html",
    "c": []
   },
   {
    "t": "Source Map",
    "f": "content/19_psa_intro/05_source_map.html",
    "c": []
   },
   {
    "t": "现状与边界",
    "f": "content/19_psa_intro/06_status_and_limits.html",
    "c": []
   },
   {
    "t": "结构化诊断",
    "f": "content/19_psa_intro/07_structured_diagnostics.html",
    "c": []
   },
   {
    "t": "实战示例：成绩报告",
    "f": "content/19_psa_intro/08_example.html",
    "c": []
   }
  ]
 },
 {
  "t": "SA 汇编与 SAB",
  "f": null,
  "c": [
   {
    "t": "SA 概念模型",
    "f": "content/03_sa_asm/01_sa_model.html",
    "c": []
   },
   {
    "t": "SA 文本汇编速览",
    "f": "content/03_sa_asm/02_sa_syntax.html",
    "c": []
   },
   {
    "t": "SAB 字节码格式概览",
    "f": "content/03_sa_asm/03_sab_format.html",
    "c": []
   },
   {
    "t": "编译管线：direct 与 fallback",
    "f": "content/03_sa_asm/04_pipeline.html",
    "c": []
   },
   {
    "t": "错误码与诊断",
    "f": "content/03_sa_asm/05_diagnostics.html",
    "c": []
   },
   {
    "t": "已知限制",
    "f": "content/03_sa_asm/06_limitations.html",
    "c": []
   },
   {
    "t": "SAB 与 SA-text 一致性进展",
    "f": "content/03_sa_asm/07_sab_parity.html",
    "c": []
   },
   {
    "t": "SAB 格式白皮书（规范）",
    "f": "content/03_sa_asm/08_sab_whitepaper.html",
    "c": []
   },
   {
    "t": "transfer：可见的所有权转移",
    "f": "content/03_sa_asm/09_ownership_transfer.html",
    "c": []
   },
   {
    "t": "直出汇编（asm）后端",
    "f": "content/03_sa_asm/10_asm_backend.html",
    "c": []
   },
   {
    "t": "memcpy：整块拷贝原语",
    "f": "content/03_sa_asm/11_memcpy.html",
    "c": []
   },
   {
    "t": "安全硬化：安全清零、恒定时间与硬件缓解",
    "f": "content/03_sa_asm/12_security_hardening.html",
    "c": []
   },
   {
    "t": "SA 底层契约：能力、失败、requires/ensures",
    "f": "content/03_sa_asm/13_contracts.html",
    "c": []
   }
  ]
 },
 {
  "t": "命令行参考",
  "f": null,
  "c": [
   {
    "t": "命令行参考总览",
    "f": "content/04_cli/01_overview.html",
    "c": [
     {
      "t": "sa sla init",
      "f": "content/04_cli/02_init.html",
      "c": []
     },
     {
      "t": "sa sla check",
      "f": "content/04_cli/03_check.html",
      "c": []
     },
     {
      "t": "sa sla build",
      "f": "content/04_cli/04_build.html",
      "c": []
     },
     {
      "t": "sa sla build-exe / build-workspace",
      "f": "content/04_cli/05_build_exe.html",
      "c": []
     },
     {
      "t": "sa sla sab（build / workspace / disasm）",
      "f": "content/04_cli/06_sab.html",
      "c": []
     },
     {
      "t": "sa sla test",
      "f": "content/04_cli/07_test.html",
      "c": []
     },
     {
      "t": "sa sla skills 与 stability",
      "f": "content/04_cli/08_skills.html",
      "c": []
     }
    ]
   },
   {
    "t": "宿主侧 sa build-exe / sa test 概览",
    "f": "content/04_cli/09_host_commands.html",
    "c": [
     {
      "t": "宿主侧 sa build-js（JS 编译目标）",
      "f": "content/04_cli/11_build_js.html",
      "c": [
       {
        "t": "四路对照基准（sa2native/sa2wasm/sa2js）",
        "f": "content/04_cli/12_sixway.html",
        "c": []
       },
       {
        "t": "bun官方bench对等测试（buffer-read-write）",
        "f": "content/04_cli/13_bun_peer.html",
        "c": []
       }
      ]
     }
    ]
   },
   {
    "t": "环境变量",
    "f": "content/04_cli/10_env_vars.html",
    "c": []
   },
   {
    "t": "SLA / SA 缓存",
    "f": "content/04_cli/14_caches.html",
    "c": []
   }
  ]
 },
 {
  "t": "插件参考",
  "f": null,
  "c": [
   {
    "t": "插件参考总览",
    "f": "content/05_plugins/01_overview.html",
    "c": [
     {
      "t": "sax — SA UI 方言插件",
      "f": "content/05_plugins/02_sax.html",
      "c": []
     },
     {
      "t": "react — SAX 上的 React 兼容层",
      "f": "content/05_plugins/03_react.html",
      "c": []
     },
     {
      "t": "mui — SAX 版 Material UI 组件库",
      "f": "content/05_plugins/04_mui.html",
      "c": []
     },
     {
      "t": "vite — SAX 热重载开发服务器",
      "f": "content/05_plugins/05_vite.html",
      "c": []
     },
     {
      "t": "tui — 终端原语插件",
      "f": "content/05_plugins/06_tui.html",
      "c": []
     },
     {
      "t": "wgpu — 浏览器 WebGPU sidecar",
      "f": "content/05_plugins/07_wgpu.html",
      "c": []
     },
     {
      "t": "3dengines — 3D 引擎插件族",
      "f": "content/05_plugins/08_3dengines.html",
      "c": []
     },
     {
      "t": "vm — 动态解释器虚拟机",
      "f": "content/05_plugins/09_vm.html",
      "c": []
     },
     {
      "t": "sla — SLA 编译器插件（概述）",
      "f": "content/05_plugins/10_sla.html",
      "c": []
     },
     {
      "t": "deno — Deno 兼容 API 插件",
      "f": "content/05_plugins/11_deno.html",
      "c": []
     },
     {
      "t": "node — Node.js 兼容门面",
      "f": "content/05_plugins/12_node.html",
      "c": []
     },
     {
      "t": "bun — Bun 兼容门面",
      "f": "content/05_plugins/19_bun.html",
      "c": []
     },
     {
      "t": "pkg — 零信任包管理器",
      "f": "content/05_plugins/13_pkg.html",
      "c": []
     },
     {
      "t": "http-client — HTTP 客户端插件",
      "f": "content/05_plugins/14_http_client.html",
      "c": []
     },
     {
      "t": "http-server — 内嵌 HTTP 服务端插件",
      "f": "content/05_plugins/15_http_server.html",
      "c": []
     },
     {
      "t": "db — 本地列式数据库插件",
      "f": "content/05_plugins/16_db.html",
      "c": []
     },
     {
      "t": "bc2sa — LLVM bitcode 逆向翻译器",
      "f": "content/05_plugins/17_bc2sa.html",
      "c": [
       {
        "t": "FFI vs bc2sa：外部代码接入路径",
        "f": "content/05_plugins/18_ffi_vs_bc2sa.html",
        "c": []
       }
      ]
     },
     {
      "t": "插件系统改进：语言前端、dev 模式与确认层",
      "f": "content/05_plugins/20_system_redesign.html",
      "c": []
     }
    ]
   }
  ]
 },
 {
  "t": "db 数据库插件",
  "f": null,
  "c": [
   {
    "t": "db 插件总览：定位与架构",
    "f": "content/10_db/01_overview.html",
    "c": [
     {
      "t": "CLI 命令详解",
      "f": "content/10_db/02_cli.html",
      "c": []
     },
     {
      "t": "SA API 八大分组",
      "f": "content/10_db/03_api.html",
      "c": []
     },
     {
      "t": "宏用法与完整示例",
      "f": "content/10_db/04_macros_usage.html",
      "c": []
     },
     {
      "t": "vs SQLite：选型对比",
      "f": "content/10_db/05_vs_sqlite.html",
      "c": []
     },
     {
      "t": "边界、性能与最佳实践",
      "f": "content/10_db/06_limits_perf.html",
      "c": []
     }
    ]
   },
   {
    "t": "VM 支持规划：可编程查询层",
    "f": "content/10_db/07_vm_support.html",
    "c": []
   },
   {
    "t": "三角对比与漏洞统计：MySQL / SQLite / db 插件",
    "f": "content/10_db/08_mysql_sqlite_compare.html",
    "c": []
   }
  ]
 },
 {
  "t": "ECS 开发（sla_ecs）",
  "f": null,
  "c": [
   {
    "t": "sla_ecs 是什么：定位与规模",
    "f": "content/11_ecs/01_overview.html",
    "c": [
     {
      "t": "架构与模块面",
      "f": "content/11_ecs/02_architecture.html",
      "c": []
     },
     {
      "t": "宏使用格局与编译器改进路线",
      "f": "content/11_ecs/03_macros.html",
      "c": []
     },
     {
      "t": "SA 层的 3d_ecs 插件契约",
      "f": "content/11_ecs/04_sa3d_ecs.html",
      "c": []
     },
     {
      "t": "已知问题与回归史",
      "f": "content/11_ecs/05_status.html",
      "c": []
     }
    ]
   }
  ]
 },
 {
  "t": "vm 虚拟机",
  "f": null,
  "c": [
   {
    "t": "vm 总览：定位与架构",
    "f": "content/12_vm/01_overview.html",
    "c": [
     {
      "t": "CLI 用法详解",
      "f": "content/12_vm/02_cli.html",
      "c": []
     },
     {
      "t": "解释器内部机制",
      "f": "content/12_vm/03_internals.html",
      "c": []
     },
     {
      "t": "FFI 桥与宿主互操作",
      "f": "content/12_vm/04_ffi_bridge.html",
      "c": []
     },
     {
      "t": "资源限制与退出码",
      "f": "content/12_vm/05_limits.html",
      "c": []
     },
     {
      "t": "端到端示例",
      "f": "content/12_vm/06_examples.html",
      "c": []
     },
     {
      "t": "Codex Ultra 集成与 SLA 速查",
      "f": "content/12_vm/07_codex_ultra.html",
      "c": []
     }
    ]
   }
  ]
 },
 {
  "t": "多平台编译",
  "f": null,
  "c": [
   {
    "t": "多平台编译矩阵总览",
    "f": "content/13_build/01_matrix.html",
    "c": []
   },
   {
    "t": "Linux 与 Windows 本地构建",
    "f": "content/13_build/02_linux_windows.html",
    "c": []
   },
   {
    "t": "交叉编译 ARM 与 macOS",
    "f": "content/13_build/03_cross_arm_mac.html",
    "c": []
   },
   {
    "t": "FreeBSD 交叉编译",
    "f": "content/13_build/04_freebsd.html",
    "c": []
   },
   {
    "t": "构建验证与故障排查",
    "f": "content/13_build/05_verify_troubleshoot.html",
    "c": []
   },
   {
    "t": "Release 与 npm 发布",
    "f": "content/13_build/06_release_npm.html",
    "c": []
   }
  ]
 },
 {
  "t": "标准库",
  "f": null,
  "c": [
   {
    "t": "标准库总览",
    "f": "content/06_stdlib/01_overview.html",
    "c": [
     {
      "t": "如何使用 sa_std：导入机制与契约体系",
      "f": "content/06_stdlib/13_usage_guide.html",
      "c": []
     },
     {
      "t": "常见配方：从打印到 HTTP 的完整示例",
      "f": "content/06_stdlib/14_recipes.html",
      "c": []
     },
     {
      "t": "io 与 print：标准输入输出",
      "f": "content/06_stdlib/02_io_print.html",
      "c": []
     },
     {
      "t": "fmt：数值与字节格式化",
      "f": "content/06_stdlib/03_fmt.html",
      "c": []
     },
     {
      "t": "string：ASCII / UTF-8 字符串",
      "f": "content/06_stdlib/04_string.html",
      "c": []
     },
     {
      "t": "collections：Vec / HashMap / Option 等",
      "f": "content/06_stdlib/05_collections.html",
      "c": []
     },
     {
      "t": "fs：文件与目录",
      "f": "content/06_stdlib/06_fs.html",
      "c": []
     },
     {
      "t": "env：环境变量与目录",
      "f": "content/06_stdlib/07_env.html",
      "c": []
     },
     {
      "t": "time：时钟、时间与睡眠",
      "f": "content/06_stdlib/08_time.html",
      "c": []
     },
     {
      "t": "process：子进程",
      "f": "content/06_stdlib/09_process.html",
      "c": []
     },
     {
      "t": "net：TCP / UDP / Unix 套接字与 HTTP/2",
      "f": "content/06_stdlib/10_net.html",
      "c": [
       {
        "t": "跨语言 std 普查：Java（OpenJDK）net × sa_std",
        "f": "content/06_stdlib/21_java_net_census.html",
        "c": []
       },
       {
        "t": "Go net 标准库 × sa_std 缺口普查",
        "f": "content/06_stdlib/22_go_net_census.html",
        "c": []
       }
      ]
     },
     {
      "t": "encoding 与 text：JSON 与正则",
      "f": "content/06_stdlib/11_encoding.html",
      "c": []
     },
     {
      "t": "term / fd / thread / testing",
      "f": "content/06_stdlib/12_term_fd_thread.html",
      "c": []
     }
    ]
   },
   {
    "t": "API 总索引",
    "f": "content/06_stdlib/15_api_index.html",
    "c": [
     {
      "t": "extern 函数契约全表",
      "f": "content/06_stdlib/16_api_externs.html",
      "c": []
     },
     {
      "t": "汇编宏清单",
      "f": "content/06_stdlib/17_api_macros.html",
      "c": []
     },
     {
      "t": "布局常量清单",
      "f": "content/06_stdlib/18_api_layout.html",
      "c": []
     }
    ]
   },
   {
    "t": "tls_client：TLS 客户端",
    "f": "content/06_stdlib/19_tls_client.html",
    "c": []
   },
   {
    "t": "ws_client：WebSocket 客户端",
    "f": "content/06_stdlib/20_ws_client.html",
    "c": []
   },
   {
    "t": "Android net 表面 × sa_std 缺口普查",
    "f": "content/06_stdlib/21_android_net_census.html",
    "c": []
   },
   {
    "t": "Unreal Engine 网络体系 × sa_std 网络面普查与缺口表",
    "f": "content/06_stdlib/23_unreal_net_census.html",
    "c": []
   },
   {
    "t": "跨语言普查：Python (CPython) net 标准库 × sa_std 缺口",
    "f": "content/06_stdlib/24_python_net_census.html",
    "c": []
   },
   {
    "t": "iOS net 表面 × sa_std 缺口普查",
    "f": "content/06_stdlib/25_ios_net_census.html",
    "c": []
   },
   {
    "t": ".NET net 表面 × sa_std 缺口普查",
    "f": "content/06_stdlib/26_dotnet_net_census.html",
    "c": []
   },
   {
    "t": "bytes：字节序列（sla_std）",
    "f": "content/06_stdlib/27_bytes.html",
    "c": []
   }
  ]
 },
 {
  "t": "SAX / MUI 界面开发",
  "f": null,
  "c": [
   {
    "t": "SAX 是什么与开发模型",
    "f": "content/07_ui/01_overview.html",
    "c": []
   },
   {
    "t": "SAX 语法规则",
    "f": "content/07_ui/02_syntax.html",
    "c": []
   },
   {
    "t": "项目结构约定",
    "f": "content/07_ui/03_project_structure.html",
    "c": []
   },
   {
    "t": "样式体系",
    "f": "content/07_ui/04_styling.html",
    "c": []
   },
   {
    "t": "组件库 mui 概览",
    "f": "content/07_ui/05_mui.html",
    "c": []
   },
   {
    "t": "react/vite 插件集成与本地预览",
    "f": "content/07_ui/06_toolchain.html",
    "c": []
   },
   {
    "t": "从零新建一个 SAX 界面工程",
    "f": "content/07_ui/07_getting_started.html",
    "c": []
   }
  ]
 },
 {
  "t": "FAQ 与故障排查",
  "f": null,
  "c": [
   {
    "t": "常见问题 FAQ",
    "f": "content/08_faq/01_faq.html",
    "c": []
   },
   {
    "t": "编译失败排查",
    "f": "content/08_faq/02_compile_failures.html",
    "c": []
   },
   {
    "t": "运行与环境问题排查",
    "f": "content/08_faq/03_runtime_env.html",
    "c": []
   },
   {
    "t": "性能与优化预期",
    "f": "content/08_faq/04_performance.html",
    "c": []
   },
   {
    "t": "当前局限与路线图状态",
    "f": "content/08_faq/05_limitations_roadmap.html",
    "c": []
   },
   {
    "t": "SCI / SLA 漏洞账页",
    "f": "content/08_faq/06_vulnerability_ledger.html",
    "c": []
   }
  ]
 },
 {
  "t": "Zig 0.17 升级对比",
  "f": null,
  "c": [
   {
    "t": "Zig 0.17 与 0.14.1 实测对比",
    "f": "content/14_zig017_perf/01_zig017_vs_014.html",
    "c": []
   }
  ]
 },
 {
  "t": "jihoo 评估：sci 的借鉴",
  "f": null,
  "c": [
   {
    "t": "jihoo 实测：自举、速度与验证",
    "f": "content/20_jihoo/01_measured.html",
    "c": []
   },
   {
    "t": "证明消检查（Farkas 证书）",
    "f": "content/20_jihoo/02_proof_elimination.html",
    "c": []
   },
   {
    "t": "借用核、drop 展开与编译速度",
    "f": "content/20_jihoo/03_borrow_drop_speed.html",
    "c": []
   }
  ]
 },
 {
  "t": "sa→C 后端",
  "f": null,
  "c": [
   {
    "t": "sa→C 总览与快速上手",
    "f": "content/15_sa2c/01_overview.html",
    "c": []
   },
   {
    "t": "运行时：按需 helper、内存与 Gas",
    "f": "content/15_sa2c/02_runtime.html",
    "c": []
   },
   {
    "t": "语义对齐：别名、f32 与间接调用",
    "f": "content/15_sa2c/03_semantics.html",
    "c": []
   },
   {
    "t": "extern 宿主绑定（staged 模拟）",
    "f": "content/15_sa2c/04_extern.html",
    "c": []
   },
   {
    "t": "验证矩阵与已知边界",
    "f": "content/15_sa2c/05_verify.html",
    "c": []
   },
   {
    "t": "sa2c 性能对比：C / JS / 解释器",
    "f": "content/15_sa2c/06_perf.html",
    "c": []
   }
  ]
 },
 {
  "t": "运行时权限与审计",
  "f": null,
  "c": [
   {
    "t": "运行时权限与审计：设计总览",
    "f": "content/16_policy/01_overview.html",
    "c": []
   }
  ]
 },
 {
  "t": "逃逸与内存溢出",
  "f": null,
  "c": [
   {
    "t": "any 逃逸：同族三洞",
    "f": "content/21_escapes_overflows/01_any_escape.html",
    "c": []
   }
  ]
 },
 {
  "t": "四个新前端与统一扩展名",
  "f": null,
  "c": [
   {
    "t": "四个新前端与统一扩展名",
    "f": "content/22_frontends/01_four_frontends.html",
    "c": []
   },
   {
    "t": "实战示例：值分类器",
    "f": "content/22_frontends/02_example.html",
    "c": []
   },
   {
    "t": "实战示例：fib、循环与向量",
    "f": "content/22_frontends/03_example.html",
    "c": []
   },
   {
    "t": "综合示例：完整语法一页通",
    "f": "content/22_frontends/04_example.html",
    "c": []
   },
   {
    "t": "实战示例：Erlang 计分板",
    "f": "content/22_frontends/05_example.html",
    "c": []
   }
  ]
 },
 {
  "t": "Playground 微型系统（长远规划）",
  "f": null,
  "c": [
   {
    "t": "SA/SLA Playground 微型系统",
    "f": "content/23_playground_os/01_overview.html",
    "c": []
   },
   {
    "t": "安全模型",
    "f": "content/23_playground_os/02_security.html",
    "c": []
   }
  ]
 },
 {
  "t": "SA2：SA 的结构化语法糖",
  "f": null,
  "c": [
   {
    "t": "SA2 总览",
    "f": "content/24_sa2/01_overview.html",
    "c": []
   },
   {
    "t": "SA2 语法与展开",
    "f": "content/24_sa2/02_syntax.html",
    "c": []
   },
   {
    "t": "SA2 实例",
    "f": "content/24_sa2/03_examples.html",
    "c": []
   }
  ]
 },
 {
  "t": "rust2asm：Rust 子集直达原生汇编",
  "f": null,
  "c": [
   {
    "t": "rust2asm 总览",
    "f": "content/25_rust2asm/01_overview.html",
    "c": []
   },
   {
    "t": ".rsa 子集与其下降",
    "f": "content/25_rust2asm/02_subset.html",
    "c": []
   },
   {
    "t": "编译速度：锚点与预估",
    "f": "content/25_rust2asm/03_speed.html",
    "c": []
   },
   {
    "t": "实战示例：求和 CLI",
    "f": "content/25_rust2asm/04_example.html",
    "c": []
   }
  ]
 },
 {
  "t": "SA3：SA2 之上的默认不可变",
  "f": null,
  "c": [
   {
    "t": "SA3 总览",
    "f": "content/26_sa3/01_overview.html",
    "c": []
   },
   {
    "t": "SA3 语法：let 与 let mut",
    "f": "content/26_sa3/02_syntax.html",
    "c": []
   },
   {
    "t": "SA3 展望：rattle 到 SA3",
    "f": "content/26_sa3/03_outlook.html",
    "c": []
   }
  ]
 }
];