# 🤖 GitHub AI 每日速报

每天自动抓取 GitHub 上最热门的 10 个 AI 开源项目，使用 DeepSeek 生成中文摘要，定时发送到你的邮箱。

## 工作原理

```
GitHub Search API → 热度排序 → 获取 README → DeepSeek 摘要 → QQ 邮箱发送
```

### 1. 数据采集

使用 GitHub Search API，通过两个维度分别搜索：

| 维度 | 策略 | 说明 |
|------|------|------|
| **新星项目** | `created:>7days-ago` | 近 7 天新建的 AI 仓库 |
| **活跃老牌** | `pushed:>7days-ago` | 近 7 天有更新的已有仓库 |

搜索关键词覆盖 AI 六大方向：`ai`、`machine-learning`、`deep-learning`、`llm`、`artificial-intelligence`、`nlp`。

### 2. 热度算法

```
热度分 = 日增星数（stars / 天数） + log₁₀(stars + 1)
```

- **速度优先**：日增星数是核心指标，新兴项目不会被老项目的高总星数压制
- **对数加成**：`log₁₀(stars+1)` 作为星数规模的柔性奖励，避免纯新项目（0 星但创建仅 1 天）霸榜
- **5:5 平衡**：最终 Top 10 中，新星项目和老牌活跃项目各占 5 席，两边不均时自动补齐

### 3. 摘要生成

调用 DeepSeek API（兼容 Anthropic SDK 接口），对每个仓库生成约 200 字的中文摘要：

- 项目核心功能
- 技术亮点或独特之处
- 为什么最近值得关注

最后再生成一段 2-3 句的开场白，概括当日 AI 趋势。

### 4. 邮件投递

通过 QQ 邮箱 SMTP 发送 HTML 邮件，支持多个收件人。

## 项目结构

```
.
├── .github/workflows/
│   └── daily-digest.yml    # GitHub Actions 定时触发
├── main.py                 # 编排入口
├── github_client.py        # GitHub Search API 封装
├── summarizer.py           # DeepSeek 摘要生成
├── email_sender.py         # QQ 邮箱 SMTP 发送
├── requirements.txt        # Python 依赖
├── .env.example            # 环境变量模板
└── .gitignore
```

## 快速开始

### 前置准备

1. **GitHub Personal Access Token** — [创建](https://github.com/settings/tokens)，勾选 `repo` 和 `workflow`
2. **DeepSeek API Key** — [DeepSeek 平台](https://platform.deepseek.com/) 获取
3. **QQ 邮箱授权码** — QQ 邮箱 → 设置 → 账户 → POP3/SMTP 服务 → 开启并获取授权码

### 本地运行

```bash
# 1. 安装依赖
pip install -r requirements.txt

# 2. 配置环境变量
cp .env.example .env
# 编辑 .env，填入你的 token、API key 和邮箱信息

# 3. 运行
python main.py
```

### 环境变量

| 变量 | 必填 | 说明 |
|------|:---:|------|
| `GH_TOKEN` | 否 | GitHub API Token，提高速率上限（匿名 10次/min → 认证 30次/min） |
| `ANTHROPIC_API_KEY` | ✅ | DeepSeek API Key |
| `ANTHROPIC_BASE_URL` | 否 | 自定义 API 端点，默认为 Anthropic 官方。DeepSeek 填 `https://api.deepseek.com/anthropic` |
| `CLAUDE_MODEL` | 否 | 模型名称，默认 `claude-haiku-4-5-20251001`。DeepSeek 推荐 `deepseek-v4-flash` |
| `QQ_EMAIL` | ✅ | QQ 邮箱地址（发件人） |
| `QQ_SMTP_AUTH_CODE` | ✅ | QQ 邮箱 SMTP 授权码 |
| `TO_EMAIL` | 否 | 收件人邮箱，支持逗号分隔多个。不填则发给 `QQ_EMAIL` |

### 定时运行

项目通过 GitHub Actions 定时执行。默认 **北京时间每天 10:00**（UTC 02:00）。

```yaml
# .github/workflows/daily-digest.yml
on:
  schedule:
    - cron: "0 2 * * *"   # UTC 02:00 = 北京时间 10:00
  workflow_dispatch:        # 支持手动触发
```

在仓库 **Settings → Secrets and variables → Actions** 中配置以下 Secrets：

- `GH_TOKEN`
- `ANTHROPIC_API_KEY`
- `QQ_EMAIL`
- `QQ_SMTP_AUTH_CODE`
- `TO_EMAIL`

你也可以随时在 Actions 页面点击 **Run workflow** 手动触发一次。

## 依赖

- Python ≥ 3.12
- [`anthropic`](https://pypi.org/project/anthropic/) — Anthropic/DeepSeek API SDK
- [`requests`](https://pypi.org/project/requests/) — HTTP 请求
- [`python-dotenv`](https://pypi.org/project/python-dotenv/) — 环境变量加载

## 设计决策

**为什么不用 GitHub Trending 页面爬虫？**
Trending 页面没有官方 API，爬虫依赖 HTML 结构容易断裂。Search API 是官方接口，更稳定。

**为什么用 DeepSeek 而不是直接调 Claude？**
DeepSeek 提供兼容 Anthropic SDK 的端点，中文摘要质量好且成本更低。

**为什么 5:5 分开排名而不是混合？**
混合排名会让高星老项目垄断，新兴项目无法露出。分别排名确保两类项目都有展示机会。

## 已知限制

- GitHub Search API 匿名速率仅 10次/分钟，建议配置 `GH_TOKEN` 提升到 30次/分钟
- GitHub Actions schedule 不保证精确准时，实际执行可能有数分钟到数十分钟延迟
- README 内容截取前 8000 字符，超长文档可能丢失尾部信息

## License

MIT
