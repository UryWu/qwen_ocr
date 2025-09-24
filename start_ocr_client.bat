MODE CON: COLS=80 LINES=30
@echo off
poetry run python qwen_ocr/upload_ocr.py %USERPROFILE%\Desktop\1.png
pause