# x-post-analyzer

用一份 X 帖子 CSV，找出哪类选题浏览最高、最稳定。默认用本地关键词规则打题材标签；加上 `--grok` 后，会调用 xAI Grok API 给每条帖子标题材和表态方式，并按批生成中文选题建议。

A small Python CLI that analyzes X (Twitter) post CSVs: post count, median/mean views, per-topic medians, and top posts, for each account and overall. Default classification uses local keyword rules. `--grok` calls the xAI Grok API to label topic and stance, then draft Chinese topic ideas.

运行时只依赖 Python 3.10+ 标准库，不需要第三方包。

Runtime depends on the Python 3.10+ standard library only.

## 安装 / Install

```bash
git clone https://github.com/houshanman-cloud/x-post-analyzer.git
cd x-post-analyzer
python3 -m venv .venv
source .venv/bin/activate   # Windows: .venv\Scripts\activate
pip install -e .
```

也可以不安装，直接：

Or run without installing:

```bash
PYTHONPATH=src python3 -m x_post_analyzer examples/sample_posts.csv
```

## 用法 / Usage

```bash
x-post-analyzer examples/sample_posts.csv
x-post-analyzer examples/sample_posts.csv -o report.md --json stats.json --top 8
x-post-analyzer posts.csv --use-existing
```

终端会打印一份摘要，并写出中文 `report.md`。`--json` 可再导出一份机器可读结果。`--use-existing` 会优先使用 CSV 里已有的题材，只给空缺行补标签。

The command prints a terminal summary and writes a Chinese `report.md`. `--json` also writes a machine-readable file. `--use-existing` keeps topics already present in the CSV and only fills blanks.

## `--grok` 模式 / Grok mode

```bash
export XAI_API_KEY=你的密钥
x-post-analyzer examples/sample_posts.csv --grok
x-post-analyzer examples/sample_posts.csv --grok --model grok-4 --batch-size 8
```

`--grok` 会调用 xAI 的 OpenAI 兼容接口 `https://api.x.ai/v1/chat/completions`（可用 `--api-base` 修改），从环境变量 `XAI_API_KEY` 读取密钥，按批给每条帖子打「题材」和「表态方式」，再根据统计结果生成中文选题建议。模型名默认是 `grok-4`，可用 `--model` 改。

If `XAI_API_KEY` is missing, the tool exits with a clear Chinese error and does not crash:

如果没有设置 `XAI_API_KEY`，程序会给出清楚的中文报错并退出，不会崩溃：

```text
未检测到环境变量 XAI_API_KEY，无法使用 --grok 模式。
请先设置：export XAI_API_KEY=你的密钥
然后再重新运行命令。密钥不会写入报告或日志。
```

密钥只从环境变量读取，不会出现在代码、报告或日志里。

The API key is read only from the environment. It is never written into source, reports, or logs.

## 输入格式 / Input CSV

完整列名（中文）可以是：

A full Chinese schema looks like:

`账号, 题材, 表态方式, 原文全文, 发布时间北京时间, 浏览, 回复, 点赞, 转发, 链接`

也兼容只有基本列的文件，例如 `账号,原文全文,浏览`，或英文列名 `account,text,views`。缺少题材、表态方式、链接等列时不会报错，会按空值或 0 补齐。浏览支持 `50000`、`50,000`、`1.2万`、`2.3k` 这类写法。

A minimal file with only account / text / views also works, as do English headers such as `account,text,views`. Missing optional columns are filled with blanks or zeros. View counts accept `50000`, `50,000`, `1.2万`, and `2.3k`.

仓库里的 `examples/sample_posts.csv` 有 48 条公开帖子样例，用来演示输入和输出。样例偏向高浏览帖，只用于展示格式，不代表这些账号的整体水位。

`examples/sample_posts.csv` contains 48 public posts for demonstration. The sample is biased toward high-view posts and is not a representative account baseline.

## 分类规则 / Topics

默认题材只有这六类：`平台/X`、`AI科技`、`币股钱`、`社会新闻`、`生活`、`其他`。本地规则按关键词加权打分，分高者胜。

Default topics are: `平台/X`, `AI科技`, `币股钱`, `社会新闻`, `生活`, and `其他`. The local classifier scores keyword weights and picks the highest.

## 输出示例 / Sample output

下面是对 `examples/sample_posts.csv` 实际跑出来的片段（本地关键词规则）：

Fragment from a real run on `examples/sample_posts.csv` (keyword rules):

```text
============================================================
X 帖子分析报告
============================================================
来源：examples/sample_posts.csv
时间：2026-12-06 09:27:32 北京时间
分类：本地关键词规则
帖子总数：48
全局浏览中位数：62,389
全局浏览均值：380,205.3
全局最高浏览：3,487,025
------------------------------------------------------------
【全局题材】
  生活：4 条｜中位数 327,960｜均值 509,229｜最高 1,372,864
  其他：18 条｜中位数 269,480｜均值 616,772.3｜最高 3,487,025
  币股钱：5 条｜中位数 260,758｜均值 416,444｜最高 990,457
  社会新闻：2 条｜中位数 185,615.5｜均值 185,615.5｜最高 309,002
  AI科技：16 条｜中位数 34,449｜均值 157,626.5｜最高 738,101
  平台/X：3 条｜中位数 10,032｜均值 45,188｜最高 124,960
------------------------------------------------------------
【全局 Top 帖子】
  1. 3,487,025 浏览｜其他｜高飞Felix @gaooofy｜🚨 GTA 史上首位七星通缉玩家诞生！…
  2. 2,238,171 浏览｜其他｜老白 @laobaishare｜国人铁了心，就没什么做不到的。…
  3. 2,234,528 浏览｜其他｜老白 @laobaishare｜一位外国老哥坚持练下颌肌肉 80 天…
  4. 1,372,864 浏览｜生活｜邵艾伦 @AlanShao111｜事到如今 最对不起的就是家人
  5. 990,457 浏览｜币股钱｜邵艾伦 @AlanShao111｜我被套成傻逼了
```

`report.md` 里还有按账号拆开的中位数、各题材表和高浏览帖原文。

The Markdown report also includes per-account medians, topic tables, and top-post text.

## 开发与测试 / Development

```bash
pip install -r requirements.txt
PYTHONPATH=src pytest -q
```

测试覆盖 CSV 解析（含缺列兼容）、规则分类、统计计算，以及用 mock 调用 Grok。没有真实的 `XAI_API_KEY` 时，不会打到真实的 Grok API。

Tests cover CSV parsing (including missing optional columns), rule classification, stats, and mocked Grok calls. Real Grok API calls are not made unless `XAI_API_KEY` is set.

## License

MIT. See [LICENSE](LICENSE).
