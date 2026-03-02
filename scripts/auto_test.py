#!/usr/bin/env python3
"""
多 Agent 系统自动化测试 - 每 5 分钟执行

特点：
- 每次测试用 AI 生成新的复杂任务（不重复）
- 包含一个大型综合任务测试
- 所有测试过程和结果保存到 memory/test-logs/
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

from core.agent import create_agent, tool_registry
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


# ========== 基础测试用例（固定） ==========

BASE_TEST_CASES = [
    {
        "id": "TC001",
        "name": "文件读取测试",
        "agent": "researcher",
        "task": "读取 /home/hung/.openclaw/workspace/multi-agent-system/README.md 并用 30 字总结",
        "timeout": 30
    },
    {
        "id": "TC002",
        "name": "目录列表测试",
        "agent": "researcher",
        "task": "列出 /home/hung/.openclaw/workspace/multi-agent-system/core 目录中的所有.py 文件并统计数量",
        "timeout": 30
    },
    {
        "id": "TC003",
        "name": "文件写入测试",
        "agent": "coder",
        "task": f"在 {TEST_CONFIG['log_dir']} 目录下创建一个测试文件 test_{datetime.now().strftime('%H%M%S')}.txt，内容为'自动化测试通过 - {datetime.now().isoformat()}'",
        "timeout": 30
    },
    {
        "id": "TC004",
        "name": "命令执行测试",
        "agent": "researcher",
        "task": "执行命令 'uptime' 并解释系统负载情况",
        "timeout": 30
    },
]


# ========== 动态任务生成器 ==========

class DynamicTaskGenerator:
    """动态生成复杂测试任务"""
    
    def __init__(self):
        self.memory = MemoryManager(TEST_CONFIG["workspace"])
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
        used = set()
        for record in self.history:
            if 'task_hash' in record:
                used.add(record['task_hash'])
        return used
    
    def _hash_task(self, task: str) -> str:
        """计算任务哈希"""
        return hashlib.md5(task.encode()).hexdigest()
    
    async def generate_complex_tasks(self) -> List[Dict]:
        """生成 5 个复杂测试任务（不重复）"""
        used_hashes = self._get_used_tasks()
        
        # 复杂任务模板池
        complex_templates = [
            # 系统分析类
            {
                "category": "系统分析",
                "templates": [
                    "分析当前系统的 CPU、内存、磁盘使用情况，生成一份 200 字的系统健康报告，包含优化建议",
                    "检查 /var/log 目录下的日志文件，统计最近 24 小时产生的日志量，分析系统活跃度",
                    "分析当前运行的进程，找出资源占用最高的 5 个进程，评估系统负载分布",
                    "检查网络配置和连接状态，生成网络健康报告",
                    "分析系统启动时间和服务运行状态，评估系统稳定性",
                ]
            },
            # 代码分析类
            {
                "category": "代码分析",
                "templates": [
                    "分析 core 目录下所有 Python 文件的导入关系，生成依赖关系图描述",
                    "统计项目中所有类的定义，分析代码架构设计模式",
                    "检查代码中的 TODO/FIXME 注释，生成技术债务报告",
                    "分析函数的平均复杂度和代码行数，评估代码质量",
                    "检查项目的文档覆盖率，生成文档完整性报告",
                ]
            },
            # 数据分析类
            {
                "category": "数据分析",
                "templates": [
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
                "templates": [
                    f"开发一个 Python 脚本保存到 {TEST_CONFIG['log_dir']}/monitor_system.py，功能是监控系统资源并输出 JSON 报告",
                    f"创建一个日志分析脚本保存到 {TEST_CONFIG['log_dir']}/analyze_logs.py，功能是解析日志文件并统计关键指标",
                    f"编写一个备份脚本保存到 {TEST_CONFIG['log_dir']}/backup_config.py，功能是备份配置文件到指定目录",
                    f"开发一个性能测试脚本保存到 {TEST_CONFIG['log_dir']}/benchmark.py，功能是测试 API 响应时间并生成报告",
                    f"创建一个数据清理脚本保存到 {TEST_CONFIG['log_dir']}/cleanup.py，功能是清理过期测试文件",
                ]
            },
            # 综合任务类
            {
                "category": "综合任务",
                "templates": [
                    "读取项目配置文件，分析配置项的完整性，生成配置健康检查报告",
                    "检查项目的依赖关系，识别未使用的依赖和缺失的依赖",
                    "分析测试覆盖率，识别未测试的代码模块",
                    "检查代码规范遵守情况，生成代码风格报告",
                    "评估项目的可维护性指标，生成改进建议",
                ]
            },
        ]
        
        # 从每个类别选一个任务
        selected_tasks = []
        task_count = 0
        
        for category_info in complex_templates:
            category = category_info["category"]
            templates = category_info["templates"]
            
            for template in templates:
                if task_count >= 5:
                    break
                
                task_hash = self._hash_task(template)
                if task_hash not in used_hashes:
                    selected_tasks.append({
                        "id": f"TC{100 + len(selected_tasks) + 1:03d}",
                        "name": f"{category}任务-{len(selected_tasks) + 1}",
                        "agent": "researcher" if "分析" in category or "数据" in category else "coder",
                        "task": template,
                        "timeout": 90,
                        "category": category,
                        "task_hash": task_hash
                    })
                    task_count += 1
        
        # 如果模板用完了，用 AI 生成新任务
        if len(selected_tasks) < 5:
            print("⚠️ 模板任务已用完，用 AI 生成新任务...")
            new_tasks = await self._generate_ai_tasks(5 - len(selected_tasks))
            selected_tasks.extend(new_tasks)
        
        return selected_tasks
    
    async def _generate_ai_tasks(self, count: int) -> List[Dict]:
        """用 AI 生成新的复杂任务"""
        try:
            agent = create_agent("researcher", task_id="task_generator")
            await agent.initialize()
            
            prompt = f"""
请生成{count}个独特的复杂测试任务，用于测试多 Agent 系统。

要求：
1. 每个任务都必须不同，有独特性
2. 任务要复杂，需要多步骤完成
3. 任务要能调用文件读写、命令执行等工具
4. 任务要能在 90 秒内完成
5. 避免与以下任务重复：{[t.get('task', '')[:50] for t in self.history[-10:]]}

输出格式（JSON 数组）：
[
  {{
    "name": "任务名称",
    "task": "任务描述",
    "category": "任务类别"
  }}
]
"""
            
            result = await agent.execute(prompt)
            await agent.cleanup()
            
            # 解析 AI 生成的任务
            tasks = []
            # 简单处理，实际应该解析 JSON
            tasks.append({
                "id": f"TC{100 + len(tasks) + 1:03d}",
                "name": f"AI 生成任务-{len(tasks) + 1}",
                "agent": "researcher",
                "task": f"根据以下要求执行任务：{result.output[:500] if result.success else '分析系统状态并生成报告'}",
                "timeout": 90,
                "category": "AI 生成",
                "task_hash": self._hash_task(result.output if result.success else "fallback")
            })
            
            return tasks
            
        except Exception as e:
            print(f"⚠️ AI 生成任务失败：{e}，使用备用任务")
            return [{
                "id": f"TC{100 + i + 1:03d}",
                "name": f"备用任务-{i + 1}",
                "agent": "researcher",
                "task": f"分析系统当前状态并生成详细报告（第{i + 1}次测试）",
                "timeout": 90,
                "category": "备用",
                "task_hash": self._hash_task(f"fallback_{i}_{datetime.now().isoformat()}")
            } for i in range(count)]
    
    async def generate_mega_task(self) -> Dict:
        """生成一个大型综合任务"""
        used_hashes = self._get_used_tasks()
        
        mega_templates = [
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
   - 保存报告到 {TEST_CONFIG['log_dir']}/mega-diagnosis-YYYYMMDD-HHMM.md
   - 包含所有分析结果和改进建议
   - 报告不少于 500 字

请逐步执行以上任务，确保每个步骤都完成。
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

请完整执行以上流程，输出详细报告。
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
   - 保存报告到 {TEST_CONFIG['log_dir']}/benchmark-YYYYMMDD-HHMM.md
   - 包含所有性能指标
   - 提供优化建议

请详细记录每个步骤的数据。
""",
                "timeout": 180
            },
        ]
        
        # 选择一个未使用的大型任务
        for template in mega_templates:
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
        
        # 如果都用过了，返回一个带时间戳的变体
        return {
            "id": "TC999",
            "name": f"🔥 大型任务：综合系统分析-{datetime.now().strftime('%H%M')}",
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
        
        # 记忆管理器
        self.memory = MemoryManager(str(self.workspace))
        
        # 动态任务生成器
        self.task_generator = DynamicTaskGenerator()
        
        # 测试记录
        self.test_records = []
        
        print(f"✅ 自动化测试器已初始化")
        print(f"   工作区：{self.workspace}")
        print(f"   日志目录：{self.log_dir}")
    
    async def run_test_case(self, test_case: Dict) -> Dict:
        """执行单个测试用例"""
        result = {
            "test_id": test_case["id"],
            "test_name": test_case["name"],
            "timestamp": datetime.now().isoformat(),
            "success": False,
            "error": None,
            "execution_time": 0.0,
            "output": None,
            "category": test_case.get("category", "未知"),
            "task_hash": test_case.get("task_hash", "")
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
            result["output"] = exec_result.output[:1000] if exec_result.output else None
            result["error"] = exec_result.error
            
            await agent.cleanup()
            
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
        emoji = "🔥" if "大型" in result["test_name"] else ""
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
    
    async def run_all_tests(self) -> List[Dict]:
        """执行所有测试用例"""
        print(f"\n{'='*60}")
        print(f"🧪 自动化测试开始 - {datetime.now().isoformat()}")
        print(f"{'='*60}")
        
        # 生成动态复杂任务
        print(f"\n🔄 生成动态复杂任务...")
        complex_tasks = await self.task_generator.generate_complex_tasks()
        print(f"✅ 生成 {len(complex_tasks)} 个复杂任务")
        
        # 生成大型任务
        print(f"\n🔥 生成大型综合任务...")
        mega_task = await self.task_generator.generate_mega_task()
        print(f"✅ 大型任务：{mega_task['name']}")
        
        # 合并所有任务
        all_tasks = BASE_TEST_CASES + complex_tasks + [mega_task]
        print(f"\n📋 总任务数：{len(all_tasks)} (基础:{len(BASE_TEST_CASES)} + 复杂:{len(complex_tasks)} + 大型:1)")
        
        results = []
        
        for test_case in all_tasks:
            print(f"\n执行 {test_case['id']}: {test_case['name']}")
            result = await self.run_test_case(test_case)
            result["is_mega"] = test_case.get("is_mega", False)
            self.log_result(result)
            results.append(result)
        
        # 更新摘要
        self.update_summary()
        
        # 生成详细报告
        self._generate_detailed_report(results)
        
        print(f"\n{'='*60}")
        print(f"✅ 自动化测试完成 - {datetime.now().isoformat()}")
        print(f"{'='*60}")
        
        return results
    
    def _generate_detailed_report(self, results: List[Dict]):
        """生成详细测试报告"""
        report_file = self.log_dir / f"test-report-{datetime.now().strftime('%Y%m%d-%H%M')}.md"
        
        report = f"""# 🦞 自动化测试详细报告

**测试时间**: {datetime.now().isoformat()}
**测试执行者**: QQ 糖 🦞

---

## 📊 测试结果摘要

| 指标 | 结果 |
|------|------|
| 总用例数 | {len(results)} |
| ✅ 通过 | {sum(1 for r in results if r['success'])} |
| ❌ 失败 | {sum(1 for r in results if not r['success'])} |
| 通过率 | {sum(1 for r in results if r['success'])/len(results)*100:.1f}% |
| 平均耗时 | {sum(r['execution_time'] for r in results)/len(results):.2f}s |

---

## 🧪 详细结果

"""
        
        for r in results:
            emoji = "🔥" if r.get("is_mega") else "✅" if r["success"] else "❌"
            report += f"### {emoji} {r['test_id']} - {r['test_name']}\n\n"
            report += f"- **类别**: {r.get('category', '-')}\n"
            report += f"- **状态**: {'通过' if r['success'] else '失败'}\n"
            report += f"- **耗时**: {r['execution_time']:.2f}秒\n"
            if r["error"]:
                report += f"- **错误**: {r['error'][:200]}\n"
            report += "\n"
        
        # 写入文件
        with open(report_file, 'w', encoding='utf-8') as f:
            f.write(report)
        
        print(f"📄 详细报告：{report_file}")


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
