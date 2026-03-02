# 步骤 1

**任务**: 列出 core 目录所有.py 文件

**状态**: completed

**结果**:

# Core 目录 Python 文件列表方法

## ⚠️ 重要说明

作为 AI 助手，我**无法直接访问您的文件系统**。以下是您可以在本地系统中列出 `core` 目录下所有 `.py` 文件的专业方法：

---

## 🔧 方法一：命令行方式

### Linux/Mac
```bash
# 基本列出
find core -name "*.py" -type f

# 详细信息
find core -name "*.py" -type f -ls

# 仅文件名
find core -name "*.py" -type f -exec basename {} \;
```

### Windows (PowerShell)
```powershell
# 基本列出
Get-ChildItem -Path "core" -Filter "*.py" -Recurse -File

# 简洁输出
Get-ChildItem core\*.py -Recurse | Select-Object Name
```

### Windows (CMD)
```cmd
dir core\*.py /s /b
```

---

## 🐍 方法二：Python 脚本

```python
import os
from pathlib import Path

# 方法 A: pathlib (推荐)
py_files = list(Path('core').rglob('*.py'))
for f in py_files:
    print(f)

# 方法 B: os.walk
for root, dirs, files in os.walk('core'):
    for file in files:
        if file.endswith('.py'):
            print(os.path.join(root, file))
```

---

## 📊 方法三：获取统计信息

```python
from pathlib import Path

core_path = Path('core')
py_files = list(core_path.rglob('*.py'))

print(f"总计：{len(py_files)} 个 Python 文件")
print("\n文件列表:")
for i, f in enumerate(py_files, 1):
    print(f"{i}. {f}")
```

---

## 🎯 推荐方案

| 场景 | 推荐方法 |
|------|---------|
| 快速查看 | `find core -name "*.py"` |
| 需要统计 | Python 脚本 |
| Windows 环境 | PowerShell |
| 集成到工具 | Python pathlib |

---

如果您能提供具体的项目结构或遇到什么问题，我可以给出更有针对性的建议！