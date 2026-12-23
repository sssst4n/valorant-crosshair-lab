# valorant-crosshair-lab

一个**零第三方依赖**的无畏契约（VALORANT）准星代码解析、校验、格式化、对比与预览小工具。

- 纯 Python 标准库实现（Python >= 3.10），无需 `pip install` 任何第三方包即可运行
- **无损保留未知字段**：遇到未定义或游戏后续新增的键值不会丢弃，也不会猜测含义，重新导出时原样保留
- 支持 `P`（主准星）、`A`（开镜 ADS）、`S`（狙击镜）三段完整解析与 SVG 渲染
- 附带单文件离线网页预览器 [`web/index.html`](web/index.html)，手机或电脑浏览器打开即用

## 功能一览

| 命令 | 说明 |
| --- | --- |
| `inspect` | 解析准星代码，输出中文参数表、有效颜色与校验提醒（支持 `--json`） |
| `format` | 标准化导出准星代码（默认精简模式，`--full` 展开所有字段） |
| `diff` | 对比两条准星代码的真实差异（自动忽略“省略默认值 vs 显式写默认值”的假差异） |
| `render` | 渲染 SVG 预览图（支持 `primary` / `ads` / `sniper`、4 种背景与缩放倍数） |

## 快速开始

在仓库根目录下直接运行（无需安装）：

```bash
# 1. 解析一条准星代码
PYTHONPATH=src python3 -m crosshair_lab inspect "0;P;c;5;h;0;f;0;0l;4;0o;2;0a;1;0f;0;1b;0"

# 2. 输出 JSON 格式结果
PYTHONPATH=src python3 -m crosshair_lab inspect "0" --json

# 3. 标准化/展开代码
PYTHONPATH=src python3 -m crosshair_lab format "0;P;c;5;h;0;0l;4;0o;2;0a;1;0f;0;1b;0" --full

# 4. 对比两条准星代码
PYTHONPATH=src python3 -m crosshair_lab diff \
  "0;P;c;5;h;0;0l;4;0o;2;0a;1;0f;0;1b;0" \
  "0;P;c;7;o;1;d;1;z;3;0b;0;1b;0"

# 5. 导出 SVG 预览图
PYTHONPATH=src python3 -m crosshair_lab render \
  "0;P;c;5;h;0;f;0;0l;4;0o;2;0a;1;0f;0;1b;0" \
  -o crosshair.svg --bg grid --zoom 6
```

也可以在本地直接打开 `web/index.html`，粘贴准星代码实时查看预览、切换背景（深灰 / 亮天 / 靶场 / 棋盘）、调整缩放并展开完整参数表。

## 项目结构

```text
valorant-crosshair-lab/
├── src/crosshair_lab/
│   ├── schema.py      # 字段定义、默认值、取值范围与预设色表（0–8）
│   ├── parser.py      # 解析、校验、无损回写与颜色计算
│   ├── diff.py        # 语义级差异对比
│   ├── svg.py         # SVG 预览渲染器
│   └── cli.py         # 命令行入口
├── web/index.html     # 零依赖离线网页预览器
├── examples/presets.json
└── tests/test_crosshair_lab.py
```

## 未知字段与准确性说明

- 本工具只对已核实的字段赋予中文说明与校验范围；如遇到顶层 `c` 等未在内置表中定义或游戏新版本增加的字段，会统一保留在 `extras` 中并在输出里标注为“未定义/保留字段”。
- 预览图按准星几何规则近似绘制，不包含实时移动/射击动态散射动画，适合快速对比结构、比例与颜色。

## 运行测试

```bash
PYTHONPATH=src python3 -m unittest discover -s tests -v
```

## License

[MIT](LICENSE)
