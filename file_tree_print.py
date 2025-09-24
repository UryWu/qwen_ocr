import os

EXCLUDE_DIRS = {".venv", "build", "temp_screenshots"}  # 需要排除的目录集合

def print_tree(dir_path, prefix=""):
    """递归打印目录树，带树状字符，排除指定目录"""
    if not os.path.exists(dir_path):
        return

    entries = os.listdir(dir_path)
    entries.sort()
    entries_count = len(entries)

    for idx, entry in enumerate(entries):
        path = os.path.join(dir_path, entry)

        # 如果是目录且在排除列表中，则跳过
        if os.path.isdir(path) and entry in EXCLUDE_DIRS:
            continue

        connector = "└── " if idx == entries_count - 1 else "├── "
        print(prefix + connector + entry)

        if os.path.isdir(path):
            extension = "    " if idx == entries_count - 1 else "│   "
            print_tree(path, prefix + extension)

if __name__ == "__main__":
    directory = "."  # 当前目录
    print(directory)
    print_tree(directory)
