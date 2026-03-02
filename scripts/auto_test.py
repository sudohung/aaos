#!/usr/bin/env python3
"""
多 Agent 系统自动化测试 - 每 5 分钟执行

记录测试结果到日志文件，便于后续分析优化
"""

import asyncio
import json
import sys
from pathlib import Path
from datetime import datetime
from typing import Dict, List, Any

# 添加项目路径
PROJECT_ROOT = Path(__file__).parent.parent
sys.path.insert(0, str(PROJECT_ROOT))

from core.agent import create_agent, tool_registry
from core.memory import MemoryManager


# ========== 测试配置 ==========

TEST_CONFIG = {
    "workspace": "/home/hung/.openclaw/workspace/multi-agent-system",
    "log_file": "/home/hung/.openclaw/workspace/multi-agent-system/memory/test-logs/automated-test.jsonl",
    "summary_file": "/home/hung/.openclaw/workspace/multi-agent-system/memory/test-logs/test-summary.md"
}


# ========== 测试用例 ==========

TEST_CASES = [
    {
        "id": "TC001",
        "name": "文件读取测试",
        "agent": "researcher",
        "task": "读取 /home/hung/.openclaw/workspace/multi-agent-system/README.md 并用 30 字总结",
        "expected": "成功读取并总结",
        "timeout": 30
    },
    {
        "id": "TC002",
        "name": "目录列表测试",
        "agent": "researcher",
        "task": "列出 /home/hung/.openclaw/workspace/multi-agent-system/core 目录中的所有.py 文件",
        "expected": "成功列出文件",
        "timeout": 30
    },
    {
        "id": "TC003",
        "name": "文件写入测试",
        "agent": "coder",
        "task": "在 /home/hung/.openclaw/workspace/multi-agent-system/memory/test-logs/ 目录下创建一个测试文件 test_output.txt，内容为'自动化测试通过'",
        "expected": "成功创建文件",
        "timeout": 30
    },
    {
        "id": "TC004",
        "name": "命令执行测试",
        "agent": "researcher",
        "task": "执行命令 'date' 并返回结果",
        "expected": "成功执行并返回日期",
        "timeout": 30
    },
    {
        "id": "TC005",
        "name": "多步骤任务测试",
        "agent": "researcher",
        "task": "1. 读取 README.md 2. 分析项目结构 3. 用 50 字总结项目状态",
        "expected": "成功完成多步骤任务",
        "timeout": 60
    },
    # ===== 复杂任务测试用例 =====
    {
        "id": "TC006",
        "name": "系统负载分析",
        "agent": "researcher",
        "task": """
        请分析当前系统负载情况：
        1. 执行 'uptime' 命令获取系统负载
        2. 执行 'free -h' 查看内存使用
        3. 执行 'df -h /' 查看磁盘使用
        4. 综合分析并给出系统健康状态评估（100 字内）
        """,
        "expected": "成功获取系统负载并分析",
        "timeout": 90
    },
    {
        "id": "TC007",
        "name": "项目代码统计",
        "agent": "researcher",
        "task": """
        请统计多 Agent 系统的代码规模：
        1. 列出 core 目录中所有.py 文件
        2. 读取每个文件并统计行数
        3. 计算总行数和平均行数
        4. 输出统计报告（包含文件数、总行数、最大文件）
        """,
        "expected": "成功生成代码统计报告",
        "timeout": 90
    },
    {
        "id": "TC008",
        "name": "开发小脚本",
        "agent": "coder",
        "task": """
        请开发一个 Python 小脚本，功能：
        1. 读取 /etc/hosts 文件
        2. 统计其中的 IP 地址数量
        3. 输出统计结果
        
        要求：
        - 脚本保存到 /home/hung/.openclaw/workspace/multi-agent-system/memory/test-logs/count_hosts.py
        - 脚本要能直接运行
        - 添加必要的错误处理
        """,
        "expected": "成功创建可运行的 Python 脚本",
        "timeout": 90
    },
    {
        "id": "TC009",
        "name": "日志分析报告",
        "agent": "researcher",
        "task": """
        请分析自动化测试日志：
        1. 读取 /home/hung/.openclaw/workspace/multi-agent-system/memory/test-logs/automated-test.jsonl
        2. 统计测试通过率和失败次数
        3. 如果有失败，分析失败原因
        4. 生成一份 200 字的测试质量报告
        """,
        "expected": "成功生成日志分析报告",
        "timeout": 90
    },
    {
        "id": "TC010",
        "name": "Git 历史分析",
        "agent": "researcher",
        "task": """
        请分析项目 Git 提交历史：
        1. 执行 'git log --oneline -10' 获取最近 10 次提交
        2. 分析提交模式和频率
        3. 识别主要开发阶段
        4. 输出 150 字的项目开发活跃度报告
        """,
        "expected": "成功生成 Git 分析报告",
        "timeout": 90
    }
]


# ========== 测试执行器 ==========

class AutomatedTester:
    """自动化测试执行器"""
    
    def __init__(self):
        self.workspace = Path(TEST_CONFIG["workspace"])
        self.log_file = Path(TEST_CONFIG["log_file"])
        self.summary_file = Path(TEST_CONFIG["summary_file"])
        
        # 确保日志目录存在
        self.log_file.parent.mkdir(parents=True, exist_ok=True)
        
        # 记忆管理器
        self.memory = MemoryManager(str(self.workspace))
        
        print(f"✅ 自动化测试器已初始化")
        print(f"   工作区：{self.workspace}")
        print(f"   日志文件：{self.log_file}")
    
    async def run_test_case(self, test_case: Dict) -> Dict:
        """执行单个测试用例"""
        result = {
            "test_id": test_case["id"],
            "test_name": test_case["name"],
            "timestamp": datetime.now().isoformat(),
            "success": False,
            "error": None,
            "execution_time": 0.0,
            "output": None
        }
        
        start_time = datetime.now().timestamp()
        
        try:
            # 创建 Agent
            agent = create_agent(test_case["agent"], task_id=f"auto_{test_case['id']}")
            await agent.initialize()
            
            # 执行任务
            exec_result = await agent.execute(test_case["task"])
            
            result["execution_time"] = datetime.now().timestamp() - start_time
            result["success"] = exec_result.success
            result["output"] = exec_result.output[:500] if exec_result.output else None
            result["error"] = exec_result.error
            
            await agent.cleanup()
            
        except Exception as e:
            result["execution_time"] = datetime.now().timestamp() - start_time
            result["error"] = str(e)
        
        return result
    
    def log_result(self, result: Dict):
        """记录测试结果"""
        # 追加到 JSONL 文件
        with open(self.log_file, 'a', encoding='utf-8') as f:
            f.write(json.dumps(result, ensure_ascii=False) + '\n')
        
        # 打印结果
        status = "✅ 通过" if result["success"] else "❌ 失败"
        print(f"  {result['test_id']} - {result['test_name']}: {status} ({result['execution_time']:.2f}秒)")
        
        if result["error"]:
            print(f"    错误：{result['error'][:100]}")
    
    def update_summary(self, results: List[Dict]):
        """更新测试摘要"""
        total = len(results)
        passed = sum(1 for r in results if r["success"])
        failed = total - passed
        
        # 读取历史结果
        history = []
        if self.log_file.exists():
            with open(self.log_file, 'r', encoding='utf-8') as f:
                for line in f:
                    if line.strip():
                        history.append(json.loads(line))
        
        # 生成摘要
        summary = f"""# 🧪 自动化测试摘要

**最后更新**: {datetime.now().isoformat()}

## 本次测试

| 指标 | 值 |
|------|------|
| 总用例数 | {total} |
| 通过 | {passed} |
| 失败 | {failed} |
| 通过率 | {passed/total*100:.1f}% |

## 详细结果

| ID | 名称 | 状态 | 耗时 | 错误 |
|----|------|------|------|------|
"""
        
        for r in results:
            status = "✅" if r["success"] else "❌"
            error = r["error"][:50] if r["error"] else "-"
            summary += f"| {r['test_id']} | {r['test_name']} | {status} | {r['execution_time']:.2f}s | {error} |\n"
        
        # 历史趋势
        summary += f"""
## 历史趋势

**总测试次数**: {len(history)}

**最近 10 次测试通过率**:
"""
        
        recent = history[-10:]
        if recent:
            recent_passed = sum(1 for r in recent if r.get("success", False))
            summary += f"- 通过率：{recent_passed/len(recent)*100:.1f}%\n"
        
        # 常见错误
        errors = [r.get("error") for r in history if r.get("error")]
        if errors:
            from collections import Counter
            error_counts = Counter(errors)
            summary += f"\n**常见错误**:\n"
            for error, count in error_counts.most_common(5):
                summary += f"- {error[:80]}... ({count}次)\n"
        
        # 写入文件
        with open(self.summary_file, 'w', encoding='utf-8') as f:
            f.write(summary)
        
        print(f"\n📊 摘要已更新：{self.summary_file}")
        print(f"   通过率：{passed/total*100:.1f}%")
    
    async def run_all_tests(self) -> List[Dict]:
        """执行所有测试用例"""
        print(f"\n{'='*60}")
        print(f"🧪 自动化测试开始 - {datetime.now().isoformat()}")
        print(f"{'='*60}")
        
        results = []
        
        for test_case in TEST_CASES:
            print(f"\n执行 {test_case['id']}: {test_case['name']}")
            result = await self.run_test_case(test_case)
            self.log_result(result)
            results.append(result)
        
        # 更新摘要
        self.update_summary(results)
        
        print(f"\n{'='*60}")
        print(f"✅ 自动化测试完成 - {datetime.now().isoformat()}")
        print(f"{'='*60}")
        
        return results


# ========== 主程序 ==========

async def main():
    """主程序"""
    tester = AutomatedTester()
    results = await tester.run_all_tests()
    
    # 返回退出码
    failed = sum(1 for r in results if not r["success"])
    return 0 if failed == 0 else 1


if __name__ == "__main__":
    exit_code = asyncio.run(main())
    sys.exit(exit_code)
