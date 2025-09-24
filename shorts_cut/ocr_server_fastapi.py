# ocr_server_fastapi.py
from fastapi import FastAPI, File, UploadFile, HTTPException
from fastapi.responses import JSONResponse
from playwright.async_api import async_playwright
from contextlib import asynccontextmanager
import os
import yaml
import asyncio
import time
import uvicorn
import pyperclip

# ======== 全局变量：长期存活的浏览器和页面 ========
_playwright_instance = None
_browser = None
_page = None
_context = None
_browser_lock = asyncio.Lock()


def load_config():
    config_path = r".\qwen_ocr\config.yml"
    if not os.path.exists(config_path):
        raise FileNotFoundError(f"配置文件不存在: {config_path}")
    with open(config_path, "r", encoding="utf-8") as f:
        config = yaml.safe_load(f)
        return config["database"]["email"], config["database"]["password"]


async def init_browser(headless=True):
    """初始化并登录浏览器"""
    global _playwright_instance, _browser, _page, _context

    async with _browser_lock:
        if _page is not None:
            try:
                await _page.title()
                print("✅ 浏览器已就绪，跳过重复初始化")
                return
            except Exception as e:
                print(f"⚠️ 页面失效，重新初始化: {e}")

        print("🚀 正在启动浏览器...")
        email, password = load_config()
        state_path = "./qwen_ocr/login_state.json"
        os.makedirs("./qwen_ocr", exist_ok=True)

        _playwright_instance = await async_playwright().start()
        _browser = await _playwright_instance.chromium.launch(headless=headless)
        print("✅ 浏览器已启动")

        if os.path.exists(state_path):
            _context = await _browser.new_context(storage_state=state_path)
            print("📂 已加载本地登录状态")
        else:
            _context = await _browser.new_context()
            print("🆕 未找到登录状态，将进行登录")

        _page = await _context.new_page()
        await _page.set_viewport_size({"width": 1280, "height": 800})

        print("🌐 正在导航到 Qwen 聊天页面...")
        await _page.goto("https://chat.qwen.ai/", wait_until="networkidle", timeout=60000)

        if await _page.locator("button:has-text('Log in')").count() > 0:
            print("🔍 检测到未登录，开始登录流程...")
            await _page.click("button:has-text('Log in')")
            await _page.wait_for_selector('input[name="email"]', state="visible", timeout=15000)
            await _page.fill('input[name="email"]', email)
            password_input = _page.locator('input[type="password"].normalize-native-input')
            await password_input.fill(password)
            await _page.click("button:has-text('Log in')")
            await _page.wait_for_selector("#chat-input", state="visible", timeout=30000)
            print("🎉 登录成功！")
            await _page.context.storage_state(path=state_path)
            print("💾 登录状态已保存")
        else:
            print("✅ 已自动登录或保持登录状态")

        print("🟢 浏览器预热完成，等待 OCR 请求...")


async def close_browser():
    """关闭浏览器"""
    global _playwright_instance, _browser, _page, _context
    async with _browser_lock:
        if _browser:
            await _browser.close()
        if _playwright_instance:
            await _playwright_instance.stop()
        _browser = None
        _page = None
        _context = None
        _playwright_instance = None
        print("🛑 浏览器已关闭")

async def do_ocr_on_page(image_path: str) -> str:
    """在已打开的页面上执行OCR"""
    global _page
    async with _browser_lock:
        if _page is None:
            raise RuntimeError("浏览器未初始化，请检查服务启动日志")

        try:
            # --- 上传图片 ---
            await _page.click(".chat-prompt-upload-group-btn", timeout=10000)
            print("✅ 已点击上传按钮组")

            async with _page.expect_file_chooser() as fc_info:
                await _page.click("text=Upload image", timeout=10000)
            file_chooser = await fc_info.value
            await file_chooser.set_files(image_path)
            print(f"🎉 文件已选择: {image_path}")

            # --- 等待上传完成 ---
            print("⏳ 等待上传动画消失...")
            await _page.wait_for_selector("svg.spinner_ajPY", state="detached", timeout=30000)
            print("⏳ 等待缩略图出现...")
            await _page.wait_for_selector("div.media img[src*='aliyuncs.com']", state="visible", timeout=30000)
            print("✅ 图片上传完成")

            # --- 发送OCR指令 ---
            await _page.wait_for_selector("#chat-input", state="visible", timeout=10000)
            await _page.fill("#chat-input", "只OCR出图中内容，不要输出多余的字。")
            await _page.click("#send-message-button")

            # --- 等待AI响应完成（文本稳定检测，兜底方案） ----------
            print("⏳ 等待AI响应（文本稳定检测）...")

            # 1. 先确保“复制”按钮已出现（上限 60 s）
            copy_btn = _page.locator("button.copy-response-button").last
            await copy_btn.wait_for(state="attached", timeout=60_000)
            await copy_btn.scroll_into_view_if_needed()

            # 2. 定位结果容器
            msg_box = copy_btn.locator("xpath=ancestor::div[contains(@class,'message-item-assistant')]")
            if await msg_box.count() == 0:          # 个别版本 DOM 结构不同
                msg_box = _page.locator("#response-content-container").last

            # 确保 msg_box 已附着在 DOM（避免后续读取时报错）
            try:
                await msg_box.wait_for(state="attached", timeout=10_000)
            except Exception:
                # 若无法等待到 msg_box 附着，也继续后续的检测（防止死锁）
                pass

            # 3. 轮询文本，直到连续若干次不再变化，并且页面不再有 loading 元素
            last_text = ""
            stable_cnt = 0
            STABLE_THRESHOLD = 2          # 连续 N 次（1 s/次）不变则认为稳定
            MAX_WAIT = 120                # 总上限 120 s
            t0 = time.time()

            # 这些选择器常见用于“AI 正在生成/思考”的 loading 元素
            loader_selectors = [
                "img.loading-image",
                "svg.spinner_ajPY",
                "div:has(img.loading-image)",
                ".loading",
            ]

            while stable_cnt < STABLE_THRESHOLD:
                if time.time() - t0 > MAX_WAIT:
                    print("⚠️ 文本稳定检测超时，返回当前内容")
                    break

                # 如果页面或该消息里仍有 loading 元素，则认为 AI 仍在思考，重置稳定计数
                loader_present = False
                for sel in loader_selectors:
                    try:
                        if await msg_box.locator(sel).count() > 0:
                            loader_present = True
                            break
                    except Exception:
                        pass
                    try:
                        if await _page.locator(sel).count() > 0:
                            loader_present = True
                            break
                    except Exception:
                        pass

                if loader_present:
                    stable_cnt = 0
                    print("💭 AI 仍在思考（检测到 loading），等待继续...")
                    await asyncio.sleep(0.5)
                    continue

                # 读取当前文本（网络抖动或 DOM 更新可能会抛异常）
                try:
                    cur = (await msg_box.inner_text()).strip()
                except Exception as e:
                    print("🔄 读取文本异常:", e)
                    cur = ""

                # 比较文本是否变化
                if cur == last_text:
                    stable_cnt += 1
                    print(f"✅ 文本稳定中 {stable_cnt}/{STABLE_THRESHOLD}，长度 {len(cur)}")
                else:
                    stable_cnt = 0
                    print(f"🔄 文本更新，长度 {len(cur)} 字符")

                last_text = cur
                await asyncio.sleep(1)

            ai_text = last_text
            print("\n📄 OCR结果:\n\n", ai_text, "\n")
            print("\n")

            # --- 写入剪贴板 ---
            pyperclip.copy(ai_text)
            print("OCR结果已经写入剪贴板")

            # --- 写入文件 ---
            output_dir = "./qwen_ocr"
            os.makedirs(output_dir, exist_ok=True)
            output_path = os.path.join(output_dir, "ai_respond.txt")
            with open(output_path, "w", encoding="utf-8") as f:
                f.write(ai_text)
            print(f"💾 已将AI响应写入文件: {output_path}")

            # --- 清理会话（可选）---
            message_count = len(await _page.locator(".message-item").all())
            if message_count > 10:
                print("🔄 对话过长，刷新页面...")
                await _page.reload()
                await _page.wait_for_selector("#chat-input", state="visible", timeout=20000)

            return ai_text

        except Exception as e:
            error_msg = f"OCR处理失败: {str(e)}"
            print("❌", error_msg)
            return error_msg


# ✅ 使用 Lifespan 管理浏览器生命周期 —— 先定义 lifespan
@asynccontextmanager
async def lifespan(app: FastAPI):
    # 启动时初始化浏览器
    await init_browser(headless=True)
    yield
    # 关闭时清理浏览器
    await close_browser()


# ✅ 创建 FastAPI 应用 —— 必须在路由定义前创建 app
app = FastAPI(
    title="Qwen OCR Service",
    description="本地截图OCR服务",
    lifespan=lifespan
)


# ✅ 路由定义 —— 必须在 app 创建之后
# ---------- 上传接口 ----------
@app.post("/ocr")
async def ocr_endpoint(file: UploadFile = File(...)):
    """接收截图文件，执行OCR，返回结果"""
    if not file.filename:
        raise HTTPException(status_code=400, detail="文件名为空")

    temp_dir = "temp_screenshots"
    os.makedirs(temp_dir, exist_ok=True)
    temp_filename = f"temp_{int(time.time())}_{file.filename}"
    temp_path = os.path.join(temp_dir, temp_filename)

    try:
        contents = await file.read()
        with open(temp_path, "wb") as f:
            f.write(contents)

        # ---- 保留最近 20 张，其余删除 ----
        keep_latest = 20
        files_sorted = sorted(
            [os.path.join(temp_dir, f) for f in os.listdir(temp_dir)],
            key=os.path.getmtime
        )
        for old in files_sorted[:-keep_latest]:          # 只保留最后 20 个
            try:
                os.remove(old)
            except Exception as e:
                print(f"⚠️ 删除旧截图失败 {old}: {e}")

        result = await do_ocr_on_page(temp_path)
        return JSONResponse(content={"text": result})

    except Exception as e:
        raise HTTPException(status_code=500, detail=str(e))
    finally:
        # 如果希望 OCR 完成后立即删文件，把下面注释打开
        # try:
        #     os.remove(temp_path)
        # except Exception as cleanup_error:
        #     print(f"⚠️ 临时文件清理失败: {cleanup_error}")
        pass


@app.get("/health")
async def health_check():
    """测试用"""
    return {"status": "running"}


if __name__ == "__main__":
    uvicorn.run("ocr_server_fastapi:app", host="127.0.0.1", port=5000, reload=False)