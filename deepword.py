import csv
import json
import os
import random
import base64
import tempfile
from openai import OpenAI
import yagmail
from datetime import datetime
from icrawler.builtin import BingImageCrawler
from weasyprint import HTML

# DeepSeek API 配置（从环境变量读取）
DEEPSEEK_API_KEY = os.environ.get("DEEPSEEK_API_KEY")
QQ_EMAIL = os.environ.get("QQ_EMAIL")
QQ_PASSWORD = os.environ.get("QQ_PASSWORD")
TO_EMAIL = os.environ.get("TO_EMAIL")

if not all([DEEPSEEK_API_KEY, QQ_EMAIL, QQ_PASSWORD, TO_EMAIL]):
    raise RuntimeError("请设置环境变量: DEEPSEEK_API_KEY, QQ_EMAIL, QQ_PASSWORD, TO_EMAIL")

client = OpenAI(api_key=DEEPSEEK_API_KEY, base_url="https://api.deepseek.com/v1")

# CSV 文件路径
CSV_FILE_PATH = '/myenv/word.csv'

# 图片缓存目录
IMAGE_CACHE_DIR = '/tmp/deepword_images'
os.makedirs(IMAGE_CACHE_DIR, exist_ok=True)


def get_random_word_from_csv():
    """从 CSV 文件中读取单词并随机选择一个"""
    try:
        with open(CSV_FILE_PATH, mode="r", encoding="utf-8") as file:
            reader = csv.reader(file)
            word_list = [row[0] for row in reader]
            random_word = random.choice(word_list)
            return random_word
    except Exception as e:
        raise Exception(f"从 CSV 文件获取随机单词失败: {e}")


def get_word_explanation(word):
    """调用 DeepSeek API 对单词进行讲解，返回结构化JSON"""
    try:
        response = client.chat.completions.create(
            model="deepseek-chat",
            messages=[
                {"role": "system", "content": "你是一个英语教学专家。"},
                {"role": "user", "content": f"""请讲解单词 "{word}"，严格按以下JSON格式返回（只返回JSON，不要加任何额外文字）：
{{
  "word": "{word}",
  "pronunciation": "音标",
  "meaning": "中文释义",
  "examples": ["例句1（英文+中文翻译）", "例句2"],
  "root_affix": "词根词缀分析",
  "variations": ["变形1", "变形2"],
  "cultural": "文化背景",
  "memory_tip": "记忆技巧",
  "story": "小故事（英文+中文翻译）"
}}"""}
            ],
            stream=False
        )
        explanation = response.choices[0].message.content
        explanation = explanation.strip()
        if explanation.startswith("```"):
            explanation = explanation.split("\n", 1)[-1]
            explanation = explanation.rsplit("```", 1)[0]
        return explanation
    except Exception as e:
        raise Exception(f"调用 DeepSeek API 失败: {e}")


def fetch_word_image(word):
    """用 Bing 图片搜索下载一张配图，返回 base64 data URI"""
    cache_path = os.path.join(IMAGE_CACHE_DIR, f"{word}.jpg")
    if os.path.exists(cache_path):
        return _to_data_uri(cache_path)

    tmpdir = tempfile.mkdtemp()
    try:
        crawler = BingImageCrawler(
            storage=dict(root_dir=tmpdir),
            downloader_threads=1
        )
        crawler.crawl(keyword=word, max_num=1, min_size=(200, 200))

        files = sorted(os.listdir(tmpdir))
        for f in files:
            fp = os.path.join(tmpdir, f)
            if os.path.isfile(fp) and not f.startswith('.'):
                # 缓存到本地
                os.rename(fp, cache_path)
                return _to_data_uri(cache_path)
    except:
        pass
    finally:
        import shutil
        shutil.rmtree(tmpdir, ignore_errors=True)

    return None


def _to_data_uri(path):
    """将图片文件转为 base64 data URI"""
    ext = os.path.splitext(path)[1].lower()
    mime = {'jpg': 'image/jpeg', 'jpeg': 'image/jpeg', 'png': 'image/png', 'gif': 'image/gif'}.get(ext, 'image/jpeg')
    with open(path, 'rb') as f:
        data = base64.b64encode(f.read()).decode()
    return f'data:{mime};base64,{data}'


def build_html_email(data, word, today, img_data_uri=None):
    """构建漂亮的HTML邮件"""
    try:
        d = json.loads(data)
    except json.JSONDecodeError:
        return f"<pre>{data}</pre>"

    word = d.get("word", word)
    pronunciation = d.get("pronunciation", "")
    meaning = d.get("meaning", "")
    examples = d.get("examples", [])
    root_affix = d.get("root_affix", "")
    variations = d.get("variations", [])
    cultural = d.get("cultural", "")
    memory_tip = d.get("memory_tip", "")
    story = d.get("story", "")

    examples_html = ""
    for ex in examples:
        parts = ex.split("（")
        en = parts[0].strip()
        cn = "（" + "（".join(parts[1:]) if len(parts) >= 2 else ""
        examples_html += f"""
        <div style="margin-bottom:10px;padding:10px 14px;background:#f8f9fa;border-left:3px solid #667eea;border-radius:4px;">
            <div style="font-size:15px;color:#333;">{en}</div>
            <div style="font-size:13px;color:#888;margin-top:4px;">{cn}</div>
        </div>"""

    variations_html = "".join(
        f'<span style="display:inline-block;background:#e8f4fd;color:#2c7be5;padding:3px 10px;border-radius:12px;font-size:13px;margin:3px 4px 3px 0;">{v}</span>'
        for v in variations
    )

    return f"""<!DOCTYPE html>
<html>
<head><meta charset="utf-8"></head>
<body style="margin:0;padding:0;background:#f0f2f5;font-family:'Segoe UI','PingFang SC','Microsoft YaHei',sans-serif;">
<div style="max-width:600px;margin:30px auto;background:#fff;border-radius:16px;overflow:hidden;box-shadow:0 4px 20px rgba(0,0,0,0.08);">

    <!-- 头部 -->
    <div style="position:relative;padding:0;text-align:center;overflow:hidden;min-height:220px;">
        {f'<img src="{img_data_uri}" alt="" style="position:absolute;top:0;left:0;width:100%;height:100%;object-fit:cover;display:block;">' if img_data_uri else ''}
        <div style="position:absolute;top:0;left:0;width:100%;height:100%;background:linear-gradient(135deg,rgba(102,126,234,0.85),rgba(118,75,162,0.88));"></div>
        <div style="position:relative;z-index:1;display:flex;flex-direction:column;justify-content:center;align-items:center;padding:30px;">
            <div style="font-size:14px;color:rgba(255,255,255,0.8);margin-bottom:8px;">📅 {today}</div>
            <div style="font-size:36px;font-weight:700;color:#fff;letter-spacing:1px;">{word}</div>
            {f'<div style="font-size:16px;color:rgba(255,255,255,0.75);margin-top:6px;">{pronunciation}</div>' if pronunciation else ''}
            <div style="font-size:18px;color:rgba(255,255,255,0.9);margin-top:10px;background:rgba(255,255,255,0.15);display:inline-block;padding:4px 20px;border-radius:20px;">{meaning}</div>
        </div>
    </div>

    <div style="padding:24px 28px;">

        {f'''
        <div style="margin-bottom:22px;">
            <div style="font-size:13px;font-weight:600;color:#667eea;text-transform:uppercase;letter-spacing:1px;margin-bottom:8px;">📖 词根词缀</div>
            <div style="font-size:15px;color:#444;line-height:1.7;">{root_affix}</div>
        </div>
        ''' if root_affix else ''}

        {f'''
        <div style="margin-bottom:22px;">
            <div style="font-size:13px;font-weight:600;color:#667eea;text-transform:uppercase;letter-spacing:1px;margin-bottom:8px;">✏️ 例句</div>
            {examples_html}
        </div>
        ''' if examples_html else ''}

        {f'''
        <div style="margin-bottom:22px;">
            <div style="font-size:13px;font-weight:600;color:#667eea;text-transform:uppercase;letter-spacing:1px;margin-bottom:8px;">🔀 变形</div>
            <div>{variations_html}</div>
        </div>
        ''' if variations_html else ''}

        {f'''
        <div style="margin-bottom:22px;">
            <div style="font-size:13px;font-weight:600;color:#667eea;text-transform:uppercase;letter-spacing:1px;margin-bottom:8px;">🌍 文化背景</div>
            <div style="font-size:15px;color:#444;line-height:1.7;">{cultural}</div>
        </div>
        ''' if cultural else ''}

        {f'''
        <div style="margin-bottom:22px;background:#fef9e7;border-radius:10px;padding:16px;">
            <div style="font-size:13px;font-weight:600;color:#f5a623;text-transform:uppercase;letter-spacing:1px;margin-bottom:6px;">🧠 记忆技巧</div>
            <div style="font-size:15px;color:#444;line-height:1.7;">{memory_tip}</div>
        </div>
        ''' if memory_tip else ''}

        {f'''
        <div style="margin-bottom:6px;">
            <div style="font-size:13px;font-weight:600;color:#667eea;text-transform:uppercase;letter-spacing:1px;margin-bottom:8px;">📚 小故事</div>
            {story}
        </div>
        ''' if story else ''}

    </div>

    <div style="background:#f7f8fc;padding:16px 28px;text-align:center;font-size:12px;color:#aaa;border-top:1px solid #eee;">
        DeepWord · 每日一词 · 坚持积累
    </div>
</div>
</body>
</html>"""


def send_email(content, word, today):
    """发送单词讲解到 QQ 邮箱（PDF附件）"""
    try:
        subject = f"每日英文单词 · {word} ({today})"

        print("正在下载配图...")
        img_data_uri = fetch_word_image(word)
        if img_data_uri:
            print("配图下载成功")
        else:
            print("未找到配图，使用纯色背景")

        html_content = build_html_email(content, word, today, img_data_uri)

        # HTML 转 PDF
        print("正在生成 PDF...")
        pdf_file = os.path.join(tempfile.gettempdir(), f"deepword_{word}_{today}.pdf")
        HTML(string=html_content).write_pdf(pdf_file)
        print(f"PDF 生成成功: {pdf_file}")

        # 发送邮件（简短正文 + PDF附件）
        yag = yagmail.SMTP(user=QQ_EMAIL, password=QQ_PASSWORD, host='smtp.qq.com', port=465, smtp_ssl=True)
        yag.send(
            to=TO_EMAIL,
            subject=subject,
            contents=f"今日单词：{word} {today}\n\nPDF 已附在邮件中，请查收。",
            attachments=pdf_file
        )

        print("邮件发送成功")
    except Exception as e:
        print(f"邮件发送失败: {e}")


if __name__ == "__main__":
    try:
        today = datetime.now().strftime("%Y-%m-%d")

        random_word = get_random_word_from_csv()
        print("获取到的随机单词:", random_word)

        word_explanation = get_word_explanation(random_word)
        print("单词讲解：\n", word_explanation[:200] + "...")

        send_email(word_explanation, random_word, today)
    except Exception as e:
        print(f"发生错误: {e}")
