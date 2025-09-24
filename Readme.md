

## 安装依赖

```shell
poetry add fastapi uvicorn python-multipart playwright pyperclip

playwright install chromium
```

或：

```shell
pip install fastapi uvicorn python-multipart playwright pyperclip

playwright install chromium
```

## 账号配置

创建或打开.\qwen_ocr\config.yml

这里是你的qwen账号的注册邮箱和密码。

```yml
database:
  email: <邮箱>
  password: <密码>
```

没有的话，去这里[通义千问](https://chat.qwen.ai/)注册一个账号。在当前设备上首次登录后，登录信息会保存在.\qwen_ocr\login_state.json。每次启动OCR服务就不需要重新登录了。



## 启动OCR服务

双击start_ocr_server.bat后启动OCR服务，等待加载完成，出现网址http://127.0.0.1:5000后，双击start_ocr_client.bat来上传图片。

>start_ocr_server.bat启动的是.\qwen_ocr\ocr_server_fastapi.py
>
>start_ocr_client.bat启动的是.\qwen_ocr\upload_ocr.py

如果你用的pip安装环境而不是poetry，那么你需要把start_ocr_server.bat、start_ocr_client.bat中的poetry run字样删掉。



识别结果保存在：G:\Projects\projects_others\qwen_ocr\qwen_ocr\ai_respond.txt，每次覆盖写。并且识别结果保存到剪贴板。

截图保存在G:\Projects\projects_others\qwen_ocr\temp_screenshots，数量超过20张的时候，删除最早的图片。



服务启动后，访问 `http://127.0.0.1:5000/docs` 可以看到自动生成的 API 文档！



## 截图上传工具

上面的start_ocr_client.bat不太好用，每次只传桌面上的1.png，使用时你需要把脚本当中图片的路径改为自己的。

或者你可以用下面这个工具：

G:\Projects\projects_others\qwen_ocr\shorts_cut\bin\shorts_cut.exe



双击运行，alt+f1启动截图，esc退出截图。

alt+f1的时候，鼠标指针没有变为十字架，按多下鼠标左键，等待鼠标指针变为十字架的时候才能正常截图。

当能正常截图后，就没有了这个alt+f1后鼠标指针就没有了变为鼠标指针十字架无法截图的问题。



## 最终效果

- 🚀 **性能更强**：FastAPI 基于 Starlette 和 Pydantic，异步支持更好。
- 📚 **自带文档**：访问 `/docs` 可交互式测试 API。
- 🔧 **类型安全**：代码更健壮，错误更早暴露。
- 😀 **免费白嫖**：疯狂白嫖qwen大模型的OCR功能，无需任何资费。大模型的OCR强于普通的OCR接口，识别率100%。

## 文件解释

```
├── Readme.md
├── browser_tab # 用浏览器扩展的形式上传图片给qwen，在点击上传按钮的时候失败
│   ├── background.js
│   ├── background.js.backup
│   └── manifest.json
├── file_tree_print.py # 生成本目录树的代码
├── poetry.lock
├── pyproject.toml # poetry项目信息
├── qwen_ocr # 主要的代码在这
│   ├── CMakeLists.txt # 编译截图工具main.cpp的，程序设计失败
│   ├── ai_respond.txt # fastapi搭建的ocr服务的ai返回，成功
│   ├── build_cpp.bat # cmake编译CMakeLists.txt的脚本，程序设计失败。
│   ├── config.yml # 登录chat.qwen.ai的账户、密码
│   ├── login_state.json # 登录成功后保存localStorage，下次免登，成功
│   ├── ocr_server_fastapi.py # 启动上传截图ocr服务,成功
│   ├── ocr_server_fastapi.py.backup # 上面的代码的存档
│   ├── upload_image.py # 上传图片ocr，成功。但是一次ocr一张图片
│   ├── upload_image.py.backup # 上面的代码的存档
│   ├── upload_image_permanent.py # 上传多张截图ocr，不完善
│   └── upload_ocr.py # 上传截图ocr客户端,成功
├── start_ocr_client.bat # 启动upload_ocr.py，多张截图ocr客户端
├── start_ocr_server.bat # 启动ocr_server_fastapi.py，多张截图ocr服务端
├── start_ocr_singleton.bat # 启动upload_image.py，只能一张
```

