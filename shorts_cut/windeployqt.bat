chcp 65001
@echo off
setlocal enabledelayedexpansion

:: 获取脚本所在目录
set "script_dir=%~dp0"
echo 脚本目录: !script_dir!

:: 删除并重新创建bin目录
if exist bin (
    rmdir /s /q bin
    echo 删除旧的bin目录
)
mkdir bin
echo 创建新的bin目录

:: 搜索当前目录下所有含Release的文件夹
set "exe_name="
for /d /r . %%d in (*Release*) do (
    if exist "%%d" (
        echo 搜索文件夹: %%d
        :: 在Release文件夹中搜索除a.exe之外的exe程序
        for %%f in ("%%d\*.exe") do (
            if /i not "%%~nxf"=="a.exe" (
                echo 找到目标程序: %%f
                set "exe_name=%%~nxf"
                :: 复制到bin目录
                copy "%%f" "bin\" >nul
                echo 已复制到bin目录: !exe_name!
            )
        )
    )
)

:: 检查是否找到目标程序
if "!exe_name!"=="" (
    echo 错误：未找到除a.exe之外的exe程序！
    pause
    exit /b 1
)

:: 强制关闭进程
taskkill /f /im "!exe_name!" >nul 2>&1
if errorlevel 1 (
    echo 进程不存在或无法终止
) else (
    echo 已终止 !exe_name! 进程
)

:: 等待2秒确保进程完全退出
timeout /t 2 /nobreak >nul

:: 再次检查是否还有残留进程
tasklist /fi "imagename eq !exe_name!" | find /i "!exe_name!" >nul
if errorlevel 1 (
    echo 进程已完全终止
) else (
    echo 警告：进程可能仍在运行
    :: 额外尝试终止
    taskkill /f /im "!exe_name!" >nul 2>&1
)


:: 使用bin目录中的exe路径
set "target_path=bin\!exe_name!"
echo 目标程序路径: !target_path!

:: 检查文件是否存在
if not exist "!target_path!" (
    echo 错误：目标程序不存在: !target_path!
    pause
    exit /b 1
)

set full_path=%script_dir%%target_path%
:: 执行Qt环境设置并运行程序
:: call G:\softwares\Qt_5.15.12\5.15.2\mingw81_64\bin\qtenv2.bat && cd /d "!script_dir!" && windeployqt "!target_path!"
call G:\softwares\Qt_5.15.12\5.15.2\mingw81_64\bin\qtenv2.bat && windeployqt "!full_path!"

echo 目标程序绝对路径: 
echo !full_path!

pause