# -*- coding: utf-8 -*-
"""
高数错题工具 · 豆包本地代理
作用：浏览器网页不能直接调用火山方舟（跨域 + 密钥泄露），由本脚本在本地转发请求。

提供两个接口：
  POST /chat    文字题目 → 文本模型出解析
  POST /vision  拍照图片(base64) → 视觉模型识图并出解析

使用步骤：
1. 安装依赖：pip install requests
2. 配置密钥（二选一）：
   - 方式A（推荐，密钥不写进代码，提交比赛材料不会泄露）：
     Windows 命令行先设置环境变量：
       set ARK_API_KEY=你的密钥
     然后再运行 python server.py
   - 方式B（临时本机用）：把下面 API_KEY 直接填进去。
   MODEL 填文本模型，VISION_MODEL 填视觉模型（在方舟在线推理开通）。
3. 运行：python server.py
4. 打开 html 页面，可文字输入，也可拍照上传。

密钥获取：https://console.volcengine.com/ark/region:cn-beijing/apikey
模型 ID：方舟「在线推理」开通后得到，形如 ep-xxxxxxxx，或直接用模型名。
  文本模型示例：doubao-seed-1-6-251015
  视觉模型示例：doubao-vision-pro-32k-2410128（以你控制台实际开通的为准）
"""

import os
import json
import requests
from http.server import BaseHTTPRequestHandler, HTTPServer

# ====== 在这里填写你的配置 ======
# 密钥优先从环境变量 ARK_API_KEY 读取；若本机临时用，也可在下面引号里直接填。
API_KEY = os.environ.get("ARK_API_KEY", "") or "在这里填密钥（或用环境变量 ARK_API_KEY）"
MODEL = "doubao-seed-2-1-turbo-260628"              # 文本模型（文字解析）
VISION_MODEL = "doubao-seed-2-1-turbo-260628"    # 视觉模型（拍照识图），2.1-turbo 支持图片输入
BASE_URL = "https://ark.cn-beijing.volces.com/api/v3/chat/completions"
PORT = 8787
# ==================================

SYSTEM_PROMPT = "你是一位耐心的高等数学助教，擅长把大一工科高数题讲清楚，输出使用规范 LaTeX 公式，行内公式用 $...$，独立公式用 $$...$$。"

VISION_INSTRUCTION = (
    "请识别图片中的高等数学题目。开头先单独一行写：题目：<抄录图片中的原题>\n"
    "然后按以下四块输出：\n"
    "1. 分步解析：一步步写出解题过程，标注定理公式与易错点；\n"
    "2. 章节归类：判断属于课本哪一章，并给出细分题型标签；\n"
    "3. 通用解题模板：这类题可复用的解题步骤；\n"
    "4. 同难度变式题：一道同考点练习题及参考答案。\n"
    "所有数学公式用 LaTeX，行内 $...$，独立 $$...$$。若图片看不清或不是数学题，请如实说明。"
)


def call_ark(messages, model):
    resp = requests.post(
        BASE_URL,
        headers={
            "Content-Type": "application/json",
            "Authorization": f"Bearer {API_KEY}",
        },
        json={"model": model, "messages": messages, "temperature": 0.3},
        timeout=180,
    )
    resp.raise_for_status()
    return resp.json()["choices"][0]["message"]["content"]


class Handler(BaseHTTPRequestHandler):
    def _cors(self):
        self.send_header("Access-Control-Allow-Origin", "*")
        self.send_header("Access-Control-Allow-Methods", "GET, POST, OPTIONS")
        self.send_header("Access-Control-Allow-Headers", "Content-Type")

    def _json(self, code, obj):
        self.send_response(code)
        self._cors()
        self.send_header("Content-Type", "application/json; charset=utf-8")
        self.end_headers()
        self.wfile.write(json.dumps(obj, ensure_ascii=False).encode("utf-8"))

    def do_OPTIONS(self):
        self.send_response(200)
        self._cors()
        self.end_headers()

    def do_GET(self):
        # 健康探测：前端启动时判断本地代理是否在线
        if self.path == "/health":
            self._json(200, {"status": "ok", "has_key": bool(API_KEY)})
            return
        self._json(404, {"error": "not found"})

    def do_POST(self):
        length = int(self.headers.get("Content-Length", 0))
        payload = json.loads(self.rfile.read(length) or "{}")

        # 文字解析
        if self.path == "/chat":
            prompt = payload.get("prompt", "")
            try:
                content = call_ark([
                    {"role": "system", "content": SYSTEM_PROMPT},
                    {"role": "user", "content": prompt},
                ], MODEL)
                self._json(200, {"content": content})
            except Exception as e:
                self._json(500, {"error": str(e)})
            return

        # 拍照识图解析：data 为 data:image/...;base64,xxxx
        if self.path == "/vision":
            data_url = payload.get("image", "")
            try:
                if not data_url:
                    self._json(400, {"error": "未收到图片"})
                    return
                messages = [{
                    "role": "user",
                    "content": [
                        {"type": "text", "text": VISION_INSTRUCTION},
                        {"type": "image_url", "image_url": {"url": data_url}},
                    ],
                }]
                content = call_ark(messages, VISION_MODEL)
                self._json(200, {"content": content})
            except Exception as e:
                import traceback
                traceback.print_exc()
                self._json(500, {"error": "识图失败：" + str(e)})
            return

        self._json(404, {"error": "not found"})

    def log_message(self, *args):
        pass


if __name__ == "__main__":
    if not os.environ.get("ARK_API_KEY") and API_KEY.startswith("在这里填"):
        print("⚠ 未检测到密钥：请先 set ARK_API_KEY=你的密钥，或在 server.py 里直接填写。")
    print(f"本地代理已启动：http://127.0.0.1:{PORT}")
    HTTPServer(("127.0.0.1", PORT), Handler).serve_forever()
#（注：内容由AI生成）
