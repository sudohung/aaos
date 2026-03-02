#!/usr/bin/env python3
"""
多 Agent 系统自动化测试 - 每 5 分钟执行

核心特点：
- 用多 Agent 系统执行真实复杂任务
- 每次生成不重复的任务
- 包含一个大型综合任务
- 所有结果保存到 memory/test-logs/
"""

import asyncio
import json
import sys
import os
from pathlib import Path
from datetime import datetime
from typing import Dict, List, Any
import hashlib

# 添加项目路径
PROJECT_ROOT = Path(__file__).parent.parent
sys.path.insert(0, str(PROJECT_ROOT))

from core.orchestrator import Orchestrator
from core.memory import MemoryManager


# ========== 测试配置 ==========

TEST_CONFIG = {
    "workspace": "/home/hung/.openclaw/workspace/multi-agent-system",
    "log_dir": "/home/hung/.openclaw/workspace/multi-agent-system/memory/test-logs",
    "history_file": "/home/hung/.openclaw/workspace/multi-agent-system/memory/test-logs/test-history.jsonl",
    "summary_file": "/home/hung/.openclaw/workspace/multi-agent-system/memory/test-logs/test-summary.md"
}

# 确保日志目录存在
Path(TEST_CONFIG["log_dir"]).mkdir(parents=True, exist_ok=True)


# ========== 动态任务生成器 ==========

class DynamicTaskGenerator:
    """动态生成复杂测试任务"""
    
    def __init__(self):
        self.history = self._load_history()
    
    def _load_history(self) -> List[Dict]:
        """加载历史测试记录"""
        history = []
        history_file = Path(TEST_CONFIG["history_file"])
        if history_file.exists():
            with open(history_file, 'r', encoding='utf-8') as f:
                for line in f:
                    if line.strip():
                        history.append(json.loads(line))
        return history
    
    def _get_used_tasks(self) -> set:
        """获取已使用过的任务哈希"""
        return set(r.get('task_hash', '') for r in self.history if r.get('task_hash'))
    
    def _hash_task(self, task: str) -> str:
        """计算任务哈希"""
        return hashlib.md5(task.encode()).hexdigest()
    
    def generate_complex_tasks(self) -> List[Dict]:
        """生成 5 个不重复的复杂任务"""
        used_hashes = self._get_used_tasks()
        
        # 复杂任务模板池（每类 5 个，随机选）
        templates = [
            # 系统分析类
            {
                "category": "系统分析",
                "agent": "researcher",
                "tasks": [
                    "分析当前系统的 CPU、内存、磁盘使用情况，执行 uptime、free -h、df -h 命令，生成 200 字系统健康报告",
                    "检查 /var/log 目录下的日志文件，统计最近 24 小时产生的日志量，分析系统活跃度",
                    "分析当前运行的进程，执行 ps aux 找出资源占用最高的 5 个进程",
                    "检查网络配置，执行 ifconfig 和 netstat 命令，生成网络健康报告",
                    "分析系统启动时间和服务运行状态，评估系统稳定性",
                ]
            },
            # 代码分析类
            {
                "category": "代码分析",
                "agent": "researcher",
                "tasks": [
                    "分析 core 目录下所有 Python 文件的导入关系，生成依赖关系描述",
                    "统计项目中所有类的定义，分析代码架构设计模式",
                    "检查代码中的 TODO/FIXME 注释，生成技术债务报告",
                    "分析函数的平均复杂度和代码行数，评估代码质量",
                    "检查项目的文档覆盖率，生成文档完整性报告",
                ]
            },
            # 数据分析类
            {
                "category": "数据分析",
                "agent": "researcher",
                "tasks": [
                    "分析自动化测试历史数据，识别性能趋势和潜在问题",
                    "统计 Git 提交历史中的代码变更模式，分析开发热点",
                    "分析测试日志中的错误模式，生成质量改进建议",
                    "检查项目文件的时间戳分布，识别活跃模块",
                    "统计代码行数变化趋势，评估项目增长速度",
                ]
            },
            # 脚本开发类
            {
                "category": "脚本开发",
                "agent": "coder",
                "tasks": [
                    f"开发一个 Python 脚本保存到 {TEST_CONFIG['log_dir']}/monitor.py，功能是监控系统资源并输出 JSON 报告",
                    f"创建日志分析脚本保存到 {TEST_CONFIG['log_dir']}/analyze.py，解析日志并统计关键指标",
                    f"编写备份脚本保存到 {TEST_CONFIG['log_dir']}/backup.py，备份配置文件到指定目录",
                    f"开发性能测试脚本保存到 {TEST_CONFIG['log_dir']}/benchmark.py，测试 API 响应时间",
                    f"创建数据清理脚本保存到 {TEST_CONFIG['log_dir']}/cleanup.py，清理过期测试文件",
                ]
            },
            # 综合任务类
            {
                "category": "综合任务",
                "agent": "researcher",
                "tasks": [
                    "读取项目配置文件，分析配置项的完整性，生成配置健康检查报告",
                    "检查项目的依赖关系，识别未使用的依赖和缺失的依赖",
                    "分析测试覆盖率，识别未测试的代码模块",
                    "检查代码规范遵守情况，生成代码风格报告",
                    "评估项目的可维护性指标，生成改进建议",
                ]
            },
        ]
        
        # 从每个类别选一个任务
        selected = []
        for cat in templates:
            for task in cat["tasks"]:
                task_hash = self._hash_task(task)
                if task_hash not in used_hashes and len(selected) < 5:
                    selected.append({
                        "id": f"TC{100 + len(selected) + 1:03d}",
                        "name": f"{cat['category']}任务-{len(selected) + 1}",
                        "agent": cat["agent"],
                        "task": task,
                        "timeout": 90,
                        "category": cat["category"],
                        "task_hash": task_hash
                    })
                    break
        
        return selected
    
    def generate_mega_task(self) -> Dict:
        """生成一个大型综合任务"""
        used_hashes = self._get_used_tasks()
        
        mega_tasks = [
            {
                "name": "全链路系统诊断",
                "task": f"""
请执行一次完整的系统诊断：

1. **系统资源分析**
   - 执行 uptime、free -h、df -h 命令
   - 分析 CPU、内存、磁盘使用趋势

2. **代码质量分析**
   - 扫描 core 目录所有.py 文件
   - 统计代码行数、函数数、类数
   - 识别代码复杂度最高的文件

3. **测试健康度分析**
   - 读取 {TEST_CONFIG['log_dir']}/automated-test.jsonl
   - 计算测试通过率趋势
   - 识别失败模式和频率

4. **Git 历史分析**
   - 分析最近 30 次提交
   - 识别开发热点模块
   - 评估开发活跃度

5. **生成综合报告**
   - 保存报告到 {TEST_CONFIG['log_dir']}/mega-diagnosis-{datetime.now().strftime('%Y%m%d-%H%M')}.md
   - 包含所有分析结果和改进建议
   - 报告不少于 500 字

请逐步执行以上任务。
""",
                "timeout": 180
            },
            {
                "name": "自动化测试框架扩展",
                "task": f"""
请为自动化测试系统开发新功能：

1. **需求分析**
   - 读取现有测试脚本 {TEST_CONFIG['workspace']}/scripts/auto_test.py
   - 分析当前测试覆盖范围
   - 识别测试盲区

2. **设计新测试用例**
   - 设计 5 个新的复杂测试场景
   - 确保与现有测试不重复
   - 覆盖边界情况和异常处理

3. **实现测试脚本**
   - 编写新的测试函数
   - 保存到 {TEST_CONFIG['log_dir']}/extended_tests.py
   - 添加完整的文档字符串

4. **验证测试**
   - 运行新测试验证可用性
   - 记录测试结果
   - 修复发现的问题

5. **生成文档**
   - 编写测试用例说明文档
   - 保存到 {TEST_CONFIG['log_dir']}/test_docs.md
   - 包含使用示例

请完整执行以上流程。
""",
                "timeout": 180
            },
            {
                "name": "性能基准测试",
                "task": f"""
请执行全面的性能基准测试：

1. **API 响应测试**
   - 执行 20 次 LLM API 调用
   - 记录每次响应时间
   - 计算平均、最大、最小值

2. **文件操作测试**
   - 读写 10 个不同大小的文件
   - 测量操作耗时
   - 分析性能瓶颈

3. **并发测试**
   - 同时执行 5 个任务
   - 测量总耗时和单个耗时
   - 评估并发效率

4. **资源监控**
   - 监控测试过程中的系统资源
   - 记录 CPU、内存峰值
   - 识别资源瓶颈

5. **生成基准报告**
   - 保存报告到 {TEST_CONFIG['log_dir']}/benchmark-{datetime.now().strftime('%Y%m%d-%H%M')}.md
   - 包含所有性能指标
   - 提供优化建议

请详细记录每个步骤的数据。
""",
                "timeout": 180
            },
        ]
        
        # 选择一个未使用的大型任务
        for template in mega_tasks:
            task_hash = self._hash_task(template["task"])
            if task_hash not in used_hashes:
                return {
                    "id": "TC999",
                    "name": f"🔥 大型任务：{template['name']}",
                    "agent": "researcher",
                    "task": template["task"],
                    "timeout": 180,
                    "category": "大型综合任务",
                    "task_hash": task_hash,
                    "is_mega": True
                }
        
        # 如果都用过了，生成带时间戳的变体
        ts = datetime.now().strftime('%H%M')
        return {
            "id": "TC999",
            "name": f"🔥 大型任务：综合系统分析-{ts}",
            "agent": "researcher",
            "task": f"""
请执行一次深度系统分析（第{len(self.history) + 1}次测试）：

1. 分析当前系统状态（CPU、内存、磁盘、网络）
2. 分析项目代码结构和质量
3. 分析测试历史数据和趋势
4. 生成综合改进建议报告
5. 保存到 {TEST_CONFIG['log_dir']}/mega-analysis-{datetime.now().strftime('%Y%m%d-%H%M')}.md

报告要求：
- 不少于 800 字
- 包含数据图表描述
- 提供具体优化建议
- 识别潜在风险
""",
            "timeout": 180,
            "category": "大型综合任务",
            "task_hash": self._hash_task(f"mega_{datetime.now().isoformat()}"),
            "is_mega": True
        }


# ========== 测试执行器 ==========

class AutomatedTester:
    """自动化测试执行器"""
    
    def __init__(self):
        self.workspace = Path(TEST_CONFIG["workspace"])
        self.log_dir = Path(TEST_CONFIG["log_dir"])
        self.history_file = Path(TEST_CONFIG["history_file"])
        self.summary_file = Path(TEST_CONFIG["summary_file"])
        
        # 多 Agent 编排器
        self.orchestrator = Orchestrator(str(self.workspace))
        
        # 记忆管理器
        self.memory = MemoryManager(str(self.workspace))
        
        # 动态任务生成器
        self.task_generator = DynamicTaskGenerator()
        
        # 测试记录
        self.test_records = []
        
        print(f"✅ 自动化测试器已初始化（多 Agent 系统）")
        print(f"   工作区：{self.workspace}")
        print(f"   日志目录：{self.log_dir}")
    
    async def run_test_case(self, test_case: Dict) -> Dict:
        """使用多 Agent 系统执行测试"""
        result = {
            "test_id": test_case["id"],
            "test_name": test_case["name"],
            "timestamp": datetime.now().isoformat(),
            "success": False,
            "error": None,
            "execution_time": 0.0,
            "output": None,
            "category": test_case.get("category", "未知"),
            "task_hash": test_case.get("task_hash", ""),
            "is_mega": test_case.get("is_mega", False)
        }
        
        start_time = datetime.now().timestamp()
        
        try:
            # 使用多 Agent 编排器执行任务
            context = {"test_id": test_case["id"]}
            
            # 提交并执行任务（run 方法会处理整个流程）
            result_output = await self.orchestrator.run(
                description=test_case["task"],
                context=context
            )
            
            result["execution_time"] = datetime.now().timestamp() - start_time
            result["success"] = result_output is not None and len(str(result_output)) > 0
            result["output"] = str(result_output)[:1000] if result_output else None
            
        except Exception as e:
            result["execution_time"] = datetime.now().timestamp() - start_time
            result["error"] = str(e)
        
        return result
    
    def log_result(self, result: Dict):
        """记录测试结果"""
        self.test_records.append(result)
        
        # 追加到历史文件
        with open(self.history_file, 'a', encoding='utf-8') as f:
            f.write(json.dumps(result, ensure_ascii=False) + '\n')
        
        # 打印结果
        status = "✅ 通过" if result["success"] else "❌ 失败"
        emoji = "🔥" if result.get("is_mega") else ""
        print(f"  {emoji} {result['test_id']} - {result['test_name']}: {status} ({result['execution_time']:.2f}秒)")
        
        if result["error"]:
            print(f"    错误：{result['error'][:100]}")
    
    def update_summary(self):
        """更新测试摘要"""
        total = len(self.test_records)
        passed = sum(1 for r in self.test_records if r["success"])
        failed = total - passed
        
        # 读取历史结果
        history = []
        if self.history_file.exists():
            with open(self.history_file, 'r', encoding='utf-8') as f:
                for line in f:
                    if line.strip():
                        history.append(json.loads(line))
        
        # 按类别统计
        category_stats = {}
        for r in self.test_records:
            cat = r.get("category", "未知")
            if cat not in category_stats:
                category_stats[cat] = {"total": 0, "passed": 0}
            category_stats[cat]["total"] += 1
            if r["success"]:
                category_stats[cat]["passed"] += 1
        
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

## 按类别统计

| 类别 | 总数 | 通过 | 通过率 |
|------|------|------|--------|
"""
        
        for cat, stats in category_stats.items():
            rate = stats["passed"]/stats["total"]*100 if stats["total"] > 0 else 0
            summary += f"| {cat} | {stats['total']} | {stats['passed']} | {rate:.1f}% |\n"
        
        # 详细结果
        summary += f"""
## 详细结果

| ID | 名称 | 类别 | 状态 | 耗时 |
|----|------|------|------|------|
"""
        
        for r in self.test_records:
            status = "✅" if r["success"] else "❌"
            emoji = "🔥" if r.get("is_mega") else ""
            summary += f"| {r['test_id']} | {emoji} {r['test_name']} | {r.get('category', '-')[:10]} | {status} | {r['execution_time']:.2f}s |\n"
        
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
        
        # 唯一任务统计
        unique_tasks = len(set(r.get("task_hash", "") for r in history if r.get("task_hash")))
        summary += f"- 唯一任务数：{unique_tasks}\n"
        
        # 写入文件
        with open(self.summary_file, 'w', encoding='utf-8') as f:
            f.write(summary)
        
        print(f"\n📊 摘要已更新：{self.summary_file}")
        print(f"   通过率：{passed/total*100:.1f}%")
        print(f"   唯一任务数：{unique_tasks}")
    
    def _send_feishu_notification(self, results: List[Dict]):
        """发送测试通知到飞书"""
        import subprocess
        
        total = len(results)
        passed = sum(1 for r in results if r["success"])
        failed = total - passed
        mega_tasks = sum(1 for r in results if r.get("is_mega"))
        avg_time = sum(r["execution_time"] for r in results) / len(results) if results else 0
        unique = len(set(r.get("task_hash", "") for r in results))
        
        status = f"⚠️ 发现 {failed} 个失败用例" if failed > 0 else "🟢 系统运行正常"
        
        message = f"""🦞 多 Agent 系统自动化测试通知

📊 测试完成报告 ({datetime.now().strftime('%H:%M')})

✅ 测试结果：{passed}/{total} 通过 ({passed/total*100:.1f}%)
📋 任务：4 基础 + {len(results)-1-mega_tasks} 复杂 + {mega_tasks} 大型
🎯 唯一任务：{unique} 个 (不重复)
⏱️ 平均：{avg_time:.1f}秒

{status}

📁 multi-agent-system/memory/test-logs/
🔄 每 5 分钟自动执行

—— QQ 糖 🦞"""
        
        webhook = "https://open.feishu.cn/open-apis/bot/v2/hook/6ffbe815-53f8-453d-ad84-f7cd66863f79"
        script = Path(__file__).parent.parent.parent / "send_feishu.sh"
        
        try:
            subprocess.run(["bash", str(script), message, webhook], capture_output=True, text=True, timeout=30)
            print(f"📬 飞书通知已发送")
        except Exception as e:
            print(f"⚠️ 飞书通知失败：{e}")
    
    async def run_all_tests(self) -> List[Dict]:
        """执行所有测试用例"""
        print(f"\n{'='*60}")
        print(f"🧪 多 Agent 系统自动化测试开始 - {datetime.now().isoformat()}")
        print(f"{'='*60}")
        
        # 生成动态复杂任务
        print(f"\n🔄 生成动态复杂任务...")
        complex_tasks = self.task_generator.generate_complex_tasks()
        print(f"✅ 生成 {len(complex_tasks)} 个复杂任务")
        
        # 生成大型任务
        print(f"\n🔥 生成大型综合任务...")
        mega_task = self.task_generator.generate_mega_task()
        print(f"✅ 大型任务：{mega_task['name']}")
        
        # 基础测试任务
        base_tasks = [
            {"id": "TC001", "name": "文件读取测试", "agent": "researcher", "task": "读取 README.md 并总结", "timeout": 30, "category": "基础"},
            {"id": "TC002", "name": "目录列表测试", "agent": "researcher", "task": "列出 core 目录所有.py 文件", "timeout": 30, "category": "基础"},
            {"id": "TC003", "name": "文件写入测试", "agent": "coder", "task": f"在 {self.log_dir} 创建测试文件", "timeout": 30, "category": "基础"},
            {"id": "TC004", "name": "命令执行测试", "agent": "researcher", "task": "执行 uptime 命令", "timeout": 30, "category": "基础"},
        ]
        
        # 合并所有任务
        all_tasks = base_tasks + complex_tasks + [mega_task]
        print(f"\n📋 总任务数：{len(all_tasks)} (基础:{len(base_tasks)} + 复杂:{len(complex_tasks)} + 大型:1)")
        
        results = []
        
        for test_case in all_tasks:
            print(f"\n执行 {test_case['id']}: {test_case['name']}")
            result = await self.run_test_case(test_case)
            self.log_result(result)
            results.append(result)
        
        # 更新摘要
        self.update_summary()
        
        # 发送飞书通知
        self._send_feishu_notification(results)
        
        print(f"\n{'='*60}")
        print(f"✅ 多 Agent 系统自动化测试完成 - {datetime.now().isoformat()}")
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
