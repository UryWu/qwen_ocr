cmake_minimum_required(VERSION 3.10)

# 项目名称和语言
project(ShotTool LANGUAGES CXX)

# 使用 C++17
set(CMAKE_CXX_STANDARD 17)
set(CMAKE_CXX_STANDARD_REQUIRED ON)

# 源码文件
add_executable(ShotTool main.cpp)

# 链接 Windows 所需库
target_link_libraries(ShotTool PRIVATE
    gdiplus
    wininet
    gdi32
    user32
    ole32
)

# 设置子系统为 Windows，使用 WinMain 作为入口
set_target_properties(ShotTool PROPERTIES
    LINK_FLAGS "/SUBSYSTEM:WINDOWS"
)