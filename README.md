# DeepWord · 每日英文单词

每天从词库中随机选取一个英文单词，调用 DeepSeek API 生成详细讲解（音标、释义、词根词缀、例句、变形、文化背景、记忆技巧、小故事），下载 Bing 配图，生成精美 PDF，通过 QQ 邮箱自动推送。

## 功能

- 随机选词 —— 从 CSV 词库中随机抽取
- DeepSeek 讲解 —— 结构化输出：音标、释义、词根词缀、例句、变形、文化背景、记忆技巧、小故事
- Bing 配图 —— 自动搜索并下载相关图片
- 生成 PDF —— HTML 渲染后转为 PDF 附件
- 邮件推送 —— 通过 QQ 邮箱（SMTP）自动发送

## 环境变量

| 变量 | 说明 |
|---|---|
| `DEEPSEEK_API_KEY` | DeepSeek API 密钥 |
| `QQ_EMAIL` | QQ 邮箱地址 |
| `QQ_PASSWORD` | QQ 邮箱 SMTP 授权码 |
| `TO_EMAIL` | 接收邮件的地址 |

## 使用

```bash
# 安装依赖
pip install openai yagmail weasyprint icrawler

# 配置环境变量
cp .env.example .env
# 编辑 .env 填入密钥

# 准备词库 CSV，路径默认为 /myenv/word.csv

# 运行
python deepword.py
```
