# 步骤 2

**任务**: 分析文本结构，提取关键信息点（如项目简介、安装步骤、使用方法、贡献指南等）

**状态**: completed

**结果**:

{
  "task": "分析文本结构，提取关键信息点",
  "context": "基于步骤 1 的限制确认（无法直接读取文件），调整为协作模式",
  "steps": [
    {
      "step_id": 2,
      "title": "用户提供文本内容",
      "description": "用户复制 README.md 或目标文档内容并粘贴至对话框",
      "actor": "user",
      "input": "本地文件内容",
      "output": "待分析文本字符串",
      "status": "pending"
    },
    {
      "step_id": 3,
      "title": "解析文档结构",
      "description": "AI 识别文本中的标题层级、段落分布及逻辑模块",
      "actor": "ai",
      "input": "待分析文本字符串",
      "output": "文档结构大纲",
      "status": "pending"
    },
    {
      "step_id": 4,
      "title": "提取关键信息点",
      "description": "AI 定位并提取项目简介、安装步骤、使用方法、贡献指南等核心板块",
      "actor": "ai",
      "input": "文档结构大纲",
      "output": "关键信息点列表",
      "status": "pending"
    },
    {
      "step_id": 5,
      "title": "完整性评估与建议",
      "description": "AI 对比标准文档规范，指出缺失内容并提供优化建议",
      "actor": "ai",
      "input": "关键信息点列表",
      "output": "评估报告与改进建议",
      "status": "pending"
    },
    {
      "step_id": 6,
      "title": "输出最终分析结果",
      "description": "AI 以结构化格式（如 Markdown 表格）呈现完整分析结果",
      "actor": "ai",
      "input": "评估报告与改进建议",
      "output": "最终分析报告",
      "status": "pending"
    }
  ]
}