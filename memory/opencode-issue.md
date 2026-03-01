# 🚨 Opencode 集成问题报告

**时间**: 2026-03-01 17:30  
**问题**: Opencode run CLI 无法在脚本中正常使用

---

## ❌ 遇到的问题

### 问题 1: 会话 ID 格式要求
**现象**: `opencode run -s` 参数要求会话 ID 必须以 `ses_` 开头  
**错误信息**:
```
ZodError: Invalid string: must start with "ses"
```
**解决**: ✅ 已修复，使用 `ses_mas_xxxxx` 格式

---

### 问题 2: Opencode run 挂起
**现象**: `opencode run` 命令在脚本调用时会挂起，不返回结果  
**测试**:
```bash
# 测试命令
echo "总结当前项目进度" > /tmp/test.md
timeout 60 opencode run -m CodingPlan/glm-5 -s ses_test123 /tmp/test.md

# 结果：超时挂起，无输出
```

**原因分析**:
1. Opencode 设计用于交互式终端 (TTY)
2. 在脚本/管道中 stdin/stdout 行为不同
3. 可能等待交互式输入

**尝试的解决方案**:
- ❌ 使用临时文件输入 → 仍然挂起
- ❌ 使用 `@file.md` 语法 → 仍然挂起
- ❌ 设置超时 → 无法完成任务
- ❌ 使用固定会话 → 仍然挂起

---

## 🤔 可行的替代方案

### 方案 1: 使用 Opencode HTTP Server (推荐)
**说明**: Opencode 提供 HTTP API 服务  
**优点**: 
- 非交互式，适合脚本调用
- 支持会话管理
- 性能更好

**缺点**: 
- 需要启动 HTTP 服务
- 需要额外配置

**实现**:
```python
import httpx

async def call_opencode_http(prompt: str):
    async with httpx.Client() as client:
        response = await client.post(
            "http://localhost:8080/v1/chat",
            json={"message": prompt, "session": "ses_xxx"}
        )
        return response.json()["response"]
```

---

### 方案 2: 使用 Direct LLM API
**说明**: 直接调用 LLM API (阿里云百炼/OpenAI 等)  
**优点**:
- 简单可靠
- 无额外依赖
- 性能好 (5-15 秒响应)

**缺点**:
- 需要 API Key
- 有 API 调用成本

**实现**: 已有 `DirectLLMRuntime` 实现 (之前版本)

---

### 方案 3: 使用 pty 伪终端
**说明**: 使用伪终端模拟交互式环境  
**优点**:
- 可能解决 TTY 问题

**缺点**:
- 实现复杂
- 稳定性差
- 不推荐

---

## 📋 建议

**推荐方案**: 使用 **Direct LLM API** 作为主要后端

**理由**:
1. Opencode CLI 设计用于交互式使用，不适合脚本调用
2. Direct LLM API 简单可靠，已有实现
3. 性能更好，无中间层

**Opencode 用途**:
- 保留作为开发/调试工具
- 手动测试时使用
- 不用于自动化脚本

---

## 🎯 需要用户决策

请确认是否：
1. **使用 Direct LLM API** 作为主要后端 (推荐)
2. **继续使用 Opencode CLI** (需要解决 TTY 问题，技术难度高)
3. **使用 Opencode HTTP Server** (需要启动额外服务)

---

**当前状态**: ⚠️ 阻塞中  
**等待决策**: 是/否/其他方案
