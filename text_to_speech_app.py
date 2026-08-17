"""
文字转人声 MP3 生成器
依赖: edge-tts, flask
运行: python text_to_speech_app.py
然后浏览器打开 http://127.0.0.1:5000
"""

import os
import sys
import uuid
import asyncio
import socket
import edge_tts
from flask import Flask, render_template, request, send_file, abort, send_from_directory, Response


def resource_path(relative_path):
    """PyInstaller 打包后获取资源文件的正确路径"""
    if hasattr(sys, '_MEIPASS'):
        return os.path.join(sys._MEIPASS, relative_path)
    return os.path.join(os.path.dirname(os.path.abspath(__file__)), relative_path)


app = Flask(__name__, template_folder=resource_path('templates'), static_folder=resource_path('static'))


@app.route('/sw.js')
def serve_sw():
    return send_from_directory(app.static_folder, 'sw.js', mimetype='application/javascript')


@app.route('/manifest.json')
def serve_manifest():
    return send_from_directory(app.static_folder, 'manifest.json', mimetype='application/json')


@app.route('/health')
def health():
    return 'OK'


def get_lan_ip():
    try:
        s = socket.socket(socket.AF_INET, socket.SOCK_DGRAM)
        s.connect(('8.8.8.8', 80))
        ip = s.getsockname()[0]
        s.close()
        return ip
    except Exception:
        return '127.0.0.1'

# 音频文件保存目录
OUTPUT_DIR = os.path.join(os.path.dirname(sys.executable if getattr(sys, 'frozen', False) else __file__), "tts_output")
os.makedirs(OUTPUT_DIR, exist_ok=True)

# 可用人声列表
VOICES = [
    # 中文女声
    ("zh-CN-XiaoxiaoNeural", "晓晓（女·温柔）"),
    ("zh-CN-XiaoyiNeural", "小艺（女·活泼）"),
    ("zh-CN-YunjianNeural", "云健（男·磁性好听）"),
    ("zh-CN-YunyaoNeural", "云瑶（女·优雅）"),
    ("zh-CN-liaoning-XiaobeiNeural", "小北（女·东北口音）"),
    ("zh-CN-shaanxi-XiaoniNeural", "小妮（女·陕西口音）"),
    # 中文男声
    ("zh-CN-YunyangNeural", "云扬（男·新闻主播）"),
    # 英文
    ("en-US-JennyNeural", "Jenny（女·美式英文）"),
    ("en-US-AriaNeural", "Aria（女·美式英文）"),
    ("en-GB-SoniaNeural", "Sonia（女·英式英文）"),
    ("en-GB-RyanNeural", "Ryan（男·英式英文）"),
]

# 语速选项
SPEEDS = [
    ("-50%", "0.5x 很慢"),
    ("-25%", "0.75x 较慢"),
    ("+0%", "1.0x 正常"),
    ("+25%", "1.25x 较快"),
    ("+50%", "1.5x 很快"),
]

# 音调选项
PITCHES = [
    ("-50Hz", "很低沉"),
    ("-25Hz", "较低"),
    ("+0Hz", "正常"),
    ("+25Hz", "较高"),
    ("+50Hz", "很高"),
]


@app.route("/")
def index():
    return render_template("index.html", voices=VOICES, speeds=SPEEDS, pitches=PITCHES)


@app.route("/generate", methods=["POST"])
def generate():
    text = request.form.get("text", "").strip()
    voice = request.form.get("voice")
    speed = request.form.get("speed", "+0%")
    pitch = request.form.get("pitch", "+0Hz")

    if not text:
        abort(400, "文本不能为空")

    if len(text) > 2000:
        abort(400, "文本不能超过2000字，当前字数：" + str(len(text)))

    filename = f"{uuid.uuid4().hex}.mp3"
    filepath = os.path.join(OUTPUT_DIR, filename)

    try:
        communicate = edge_tts.Communicate(text, voice, rate=speed, pitch=pitch)
        asyncio.run(communicate.save(filepath))
    except Exception as e:
        abort(500, f"TTS 生成失败: {str(e)}")

    return send_file(filepath, mimetype="audio/mpeg", as_attachment=True, download_name=f"tts_{uuid.uuid4().hex[:8]}.mp3")


if __name__ == "__main__":
    lan_ip = get_lan_ip()
    port = int(os.environ.get('PORT', 5000))
    print("=" * 50)
    print("TTS App Started!")
    if os.environ.get('PORT'):
        print("Cloud mode:  listening on port %s" % port)
    else:
        print("电脑访问:  http://127.0.0.1:5000")
        print("手机访问:  http://%s:5000" % lan_ip)
        print("(手机需与电脑连同一WiFi)")
    print("=" * 50)
    app.run(host="0.0.0.0", port=port, debug=False)
