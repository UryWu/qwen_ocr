from playwright.sync_api import sync_playwright
import time
import os
import yaml

email = ""
password = ""

# 读取 yml 文件
with open(r".\qwen_ocr\config.yml", "r", encoding="utf-8") as f:
    config = yaml.safe_load(f)
    email = config["database"]["email"]
    password = config["database"]["password"]


def upload_image_and_ocr(image_path: str):
    if not os.path.exists(image_path):
        raise FileNotFoundError(f"文件不存在: {image_path}")

    # 👇 定义登录状态文件路径
    state_path = "./qwen_ocr/login_state.json"

    with sync_playwright() as p:
        browser = p.chromium.launch(headless=False)

        # ========== 加载或创建上下文 ==========
        if os.path.exists(state_path):
            context = browser.new_context(storage_state=state_path)
            print("📂 已加载本地登录状态")
        else:
            context = browser.new_context()
            print("🆕 未找到登录状态，将进行登录")

        page = context.new_page()

        # ========== 修复：URL 末尾不能有空格！==========
        page.goto("https://chat.qwen.ai/", wait_until="networkidle")

        # ========== 自动登录流程 ==========
        if page.locator("button:has-text('Log in')").count() > 0:
            print("🔍 检测到未登录，开始登录流程...")

            page.click("button:has-text('Log in')")
            print("✅ 已点击登录按钮")

            page.wait_for_selector('input[name="email"]', state="visible")
            page.fill('input[name="email"]', email)
            print(f"✅ 已填写邮箱: {email}")

            password_input = page.locator('input[type="password"].normalize-native-input')
            password_input.fill(password)
            print("✅ 已填写密码")

            page.click("button:has-text('Log in')")
            print("✅ 已提交登录表单")

            page.wait_for_selector("#chat-input", state="visible", timeout=10000)
            print("🎉 登录成功！")

            # 👇 登录成功后，保存状态供下次使用
            page.context.storage_state(path=state_path)
            print("💾 登录状态已保存到 ./qwen_ocr/login_state.json")
        else:
            print("✅ 已通过状态文件自动登录，跳过登录流程")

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
        copy_button.wait_for(state="attached", timeout=60000)  # 存在于DOM
        copy_button.scroll_into_view_if_needed()  # 滚动到可视区域
        print("✅ AI响应已加载完成")

        # --- 获取AI响应内容 ---
        last_ai_message_container = copy_button.locator("xpath=ancestor::div[contains(@class, 'message-item-assistant')]").first
        print(f"一共有 {last_ai_message_container.count()} 条AI消息容器")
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


# 使用
upload_image_and_ocr(r"C:\Users\UryWu\Desktop\1.png")