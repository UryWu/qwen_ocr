from playwright.sync_api import sync_playwright
import time
import os
import yaml

# ======== 全局变量：长期存活的浏览器和页面 ========
_playwright_instance = None
_browser = None
_page = None
_context = None


def load_config():
    with open(r".\qwen_ocr\config.yml", "r", encoding="utf-8") as f:
        config = yaml.safe_load(f)
        return config["database"]["email"], config["database"]["password"]


def ensure_browser_launched(headless=False):
    """确保浏览器和页面已启动并登录，如未启动则初始化"""
    global _playwright_instance, _browser, _page, _context

    if _page is not None:
        # 检查页面是否还活着（可选）
        try:
            _page.title()  # 简单检测
            print("✅ 浏览器和页面已就绪，复用现有实例")
            return
        except:
            print("⚠️ 页面已失效，重新启动...")
            close_browser()

    email, password = load_config()
    state_path = "./qwen_ocr/login_state.json"

    _playwright_instance = sync_playwright().start()
    _browser = _playwright_instance.chromium.launch(headless=headless)

    # 加载登录状态或新建上下文
    if os.path.exists(state_path):
        _context = _browser.new_context(storage_state=state_path)
        print("📂 已加载本地登录状态")
    else:
        _context = _browser.new_context()
        print("🆕 未找到登录状态，将进行登录")

    _page = _context.new_page()

    # 访问页面
    _page.goto("https://chat.qwen.ai/", wait_until="networkidle")  # 修复多余空格！

    # 自动登录
    if _page.locator("button:has-text('Log in')").count() > 0:
        print("🔍 检测到未登录，开始登录流程...")

        _page.click("button:has-text('Log in')")
        _page.wait_for_selector('input[name="email"]', state="visible")
        _page.fill('input[name="email"]', email)
        password_input = _page.locator('input[type="password"].normalize-native-input')
        password_input.fill(password)
        _page.click("button:has-text('Log in')")

        _page.wait_for_selector("#chat-input", state="visible", timeout=10000)
        print("🎉 登录成功！")

        # 保存登录状态
        _page.context.storage_state(path=state_path)
        print("💾 登录状态已保存")
    else:
        print("✅ 已自动登录，跳过登录流程")


def close_browser():
    """手动关闭浏览器，释放资源"""
    global _playwright_instance, _browser, _page, _context
    if _browser:
        _browser.close()
    if _playwright_instance:
        _playwright_instance.stop()
    _browser = None
    _page = None
    _context = None
    _playwright_instance = None
    print("🛑 浏览器已关闭")


def upload_image_and_ocr(image_path: str):
    if not os.path.exists(image_path):
        raise FileNotFoundError(f"文件不存在: {image_path}")

    # 确保浏览器已启动并登录
    ensure_browser_launched(headless=False)  # 第一次调用时启动，后续复用

    page = _page  # 复用全局页面

    # --- 上传图片 ---
    page.click(".chat-prompt-upload-group-btn")
    print("✅ 已点击上传按钮组")

    with page.expect_file_chooser() as fc_info:
        page.click("text=Upload image")
        print("✅ 已触发文件选择器")

    file_chooser = fc_info.value
    file_chooser.set_files(image_path)
    print(f"🎉 文件已选择: {image_path}")

    # --- 等待上传完成 ---
    print("⏳ 等待图片上传中动画消失...")
    page.wait_for_selector("svg.spinner_ajPY", state="detached", timeout=30000)

    print("⏳ 等待图片缩略图加载完成...")
    page.wait_for_selector("div.media img[src*='aliyuncs.com']", state="visible", timeout=30000)
    print("✅ 图片已上传并显示缩略图")

    # --- 填写OCR指令并发送 ---
    page.wait_for_selector("#chat-input", state="visible")
    page.fill("#chat-input", "只OCR出图中内容，不要输出多余的字。")
    print("✅ 已填入OCR指令")

    page.click("#send-message-button")
    print("✅ 已点击发送按钮")

    # --- 智能等待AI响应完成（等待复制按钮出现）---
    print("⏳ 等待AI响应完成...")
    copy_button = page.locator("button.copy-response-button").last
    copy_button.wait_for(state="attached", timeout=60000)
    copy_button.scroll_into_view_if_needed()
    print("✅ AI响应已加载完成")

    # --- 获取AI响应内容 ---
    last_ai_message_container = copy_button.locator("xpath=ancestor::div[contains(@class, 'message-item-assistant')]").first
    if last_ai_message_container.count() == 0:
        last_ai_message = page.locator("#response-content-container").last
    else:
        last_ai_message = last_ai_message_container.locator("#response-content-container")

    try:
        ai_text = last_ai_message.inner_text().strip()
    except Exception as e:
        print("❌ 获取AI响应文本失败:", e)
        ai_text = "[ERROR] 未能获取到AI响应内容"

    print("📄 AI响应内容：")
    print(ai_text)

    # --- 点击复制按钮 ---
    copy_button.click(timeout=10000)
    print("📋 已点击复制按钮")

    # --- 写入文件 ---
    output_dir = "./qwen_ocr"
    os.makedirs(output_dir, exist_ok=True)
    output_path = os.path.join(output_dir, "ai_respond.txt")
    with open(output_path, "w", encoding="utf-8") as f:
        f.write(ai_text)
    print(f"💾 已将AI响应写入文件: {output_path}")

    return ai_text  # 可选：返回结果便于后续处理


# ======== 使用示例 ========
if __name__ == "__main__":
    try:
        # 第一次调用：启动浏览器 + 登录
        upload_image_and_ocr(r"C:\Users\UryWu\Desktop\1.png")

        # 第二次调用：直接复用，秒传！
        time.sleep(5)  # 模拟间隔
        upload_image_and_ocr(r"C:\Users\UryWu\Desktop\2.png")

        # 第三次...
        # upload_image_and_ocr(r"C:\Users\UryWu\Desktop\3.png")

    finally:
        # 程序结束前手动关闭浏览器（可选）
        close_browser()