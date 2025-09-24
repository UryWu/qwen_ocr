# upload_ocr.py
import requests
import sys
import os

# 本地 OCR 服务地址
url = "http://127.0.0.1:5000/ocr"

# 从命令行参数获取图片路径
if len(sys.argv) < 2:
    print("❌ 用法: python upload_ocr.py <图片路径>")
    print("示例: python upload_ocr.py C:\\Users\\UryWu\\Desktop\\1.png")
    exit(1)

image_path = sys.argv[1]  # 第一个参数就是图片路径

# 检查文件是否存在
if not os.path.exists(image_path):
    print(f"❌ 文件不存在: {image_path}")
    exit(1)

# 打开文件并上传
try:
    with open(image_path, 'rb') as f:
        files = {'file': (os.path.basename(image_path), f, 'image/png')}
        print(f"📤 正在上传 {image_path} ...")
        response = requests.post(url, files=files)

    # 输出结果
    if response.status_code == 200:
        result = response.json()
        print("✅ OCR 成功！")
        print("📄 结果文本：\n")
        print(result.get("text", ""))
        print("\n")
    else:
        print(f"❌ 请求失败，状态码：{response.status_code}")
        print("错误详情：", response.text)

except Exception as e:
    print(f"⚠️ 发生异常：{e}")