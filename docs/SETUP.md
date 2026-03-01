# 配置说明 - API Key

**重要**: 系统需要有效的阿里云百炼 API Key 才能运行。

---

## ⚠️ 当前问题

**状态**: ❌ API Key 无效/超时

**当前配置**:
```yaml
api_key: "sk-sp-de6e887faf1f49acbad120766050fdd9"
```

**错误**: API 连接超时或 401 认证失败

---

## 🔧 解决方法

### 1. 获取 API Key

访问阿里云百炼控制台：
https://dashscope.console.aliyun.com/

1. 登录阿里云账号
2. 进入"API-KEY 管理"
3. 创建新的 API Key
4. 复制 Key（格式：`sk-xxxxxxxxxxxxxxxx`）

### 2. 配置 API Key

编辑配置文件：
```bash
vim /home/hung/.openclaw/workspace/multi-agent-system/config/llm.yaml
```

修改为：
```yaml
llm:
  dashscope:
    base_url: "https://coding.dashscope.aliyuncs.com/v1"
    api_key: "sk-你的真实 API-Key"  # ← 替换这里
    models:
      qwen3.5-plus: "qwen3.5-plus"
```

### 3. 验证配置

运行测试：
```bash
cd /home/hung/.openclaw/workspace/multi-agent-system
python3 main.py submit "你好"
```

成功输出：
```
🔍 检查配置...
   ✅ API Key 有效

🔍 规划任务...
   分解为 1 个步骤

⚙️  执行任务...
✅ 完成

============================================================
📄 结果:
============================================================
你好！有什么我可以帮你的吗？
```

---

## 🧪 测试命令

### 快速测试
```bash
python3 -c "
import requests
r = requests.post(
    'https://coding.dashscope.aliyuncs.com/v1/chat/completions',
    headers={'Authorization': 'Bearer sk-你的 Key'},
    json={'model': 'qwen3.5-plus', 'messages': [{'role': 'user', 'content': 'hi'}]},
    timeout=5
)
print(f'状态码：{r.status_code}')
print('✅ 成功' if r.status_code == 200 else f'❌ 失败：{r.text}')
"
```

### 完整测试
```bash
python3 tests/test_all.py
```

---

## 📋 常见问题

### Q: 401 错误
**A**: API Key 无效或过期，重新获取

### Q: 连接超时
**A**: 
1. 检查网络连接
2. 检查防火墙设置
3. 尝试更换 API 端点

### Q: 429 错误
**A**: API 调用频率超限，等待或升级配额

---

## 🔒 安全提示

- ⚠️ 不要将 API Key 提交到 Git
- ⚠️ 不要公开分享 API Key
- ⚠️ 定期轮换 API Key

---

**最后更新**: 2026-03-01  
**状态**: ⚠️ 需要配置有效 API Key
