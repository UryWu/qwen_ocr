#!/usr/bin/env python3
"""
简单的测试服务器，用于接收图片并返回测试响应
运行命令：python test_server.py
"""

from flask import Flask, request, jsonify
import os
from datetime import datetime

app = Flask(__name__)

# 创建保存图片的目录
UPLOAD_FOLDER = 'uploads'
if not os.path.exists(UPLOAD_FOLDER):
    os.makedirs(UPLOAD_FOLDER)

@app.route('/ocr', methods=['POST'])
def ocr():
    """接收图片并返回测试响应"""
    try:
        # 检查multipart/form-data格式的文件上传
        if 'image' in request.files:
            file = request.files['image']
            if file.filename == '':
                return jsonify({'error': '没有选择文件'}), 400
            
            # 生成文件名
            timestamp = datetime.now().strftime("%Y%m%d_%H%M%S")
            filename = f"test_image_{timestamp}.png"
            filepath = os.path.join(UPLOAD_FOLDER, filename)
            
            # 保存图片
            file.save(filepath)
            file_size = os.path.getsize(filepath)
            
            print(f"接收到multipart/form-data图片，已保存为: {filepath}")
            print(f"图片大小: {file_size} 字节")
            print(f"文件名: {file.filename}")
            print(f"Content-Type: {file.content_type}")
        
        # 检查原始图片数据
        elif request.data:
            # 生成文件名
            timestamp = datetime.now().strftime("%Y%m%d_%H%M%S")
            filename = f"test_image_{timestamp}.png"
            filepath = os.path.join(UPLOAD_FOLDER, filename)
            
            # 保存图片
            with open(filepath, 'wb') as f:
                f.write(request.data)
            
            print(f"接收到原始图片数据，已保存为: {filepath}")
            print(f"图片大小: {len(request.data)} 字节")
            file_size = len(request.data)
        else:
            return jsonify({'error': '没有接收到图片数据，请使用multipart/form-data或原始图片数据格式'}), 400
        
        # 返回测试响应
        response = {
            'status': 'success',
            'message': '图片接收成功',
            'filename': filename,
            'file_size': file_size,
            'timestamp': timestamp,
            'test_data': '这是测试服务器的响应，表示图片已成功接收',
            'request_format': 'multipart/form-data' if 'image' in request.files else 'raw_data'
        }
        
        return jsonify(response)
    
    except Exception as e:
        print(f"处理请求时出错: {e}")
        return jsonify({'error': str(e)}), 500

@app.route('/')
def index():
    """首页，显示服务器状态"""
    return '''
    <h1>测试服务器运行中</h1>
    <p>服务器已启动，可以接收图片上传请求。</p>
    <p>上传端点: POST http://127.0.0.1:5000/ocr</p>
    <p>上传格式: 原始图片数据 (Content-Type: image/png)</p>
    '''

if __name__ == '__main__':
    print("启动测试服务器...")
    print("服务器地址: http://127.0.0.1:5000")
    print("上传端点: POST http://127.0.0.1:5000/ocr")
    print("按 Ctrl+C 停止服务器")
    
    app.run(host='127.0.0.1', port=5000, debug=True)
