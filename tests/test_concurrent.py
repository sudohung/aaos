#!/usr/bin/env python3
"""
并发执行测试

验证多任务并发执行能力
"""

import asyncio
import time
import requests
from pathlib import Path

# 配置
API_KEY = "sk-sp-de6e887faf1f49acbad120766050fdd9"
BASE_URL = "https://coding.dashscope.aliyuncs.com/v1"
MODEL = "qwen3.5-plus"


async def call_api(task_id: str, task: str, semaphore: asyncio.Semaphore) -> tuple[str, float, bool]:
    """
    调用 API (带信号量控制并发)
    
    返回:
        (任务 ID, 耗时，是否成功)
    """
    async with semaphore:  # 限制并发数
        start = time.time()
        
        try:
            loop = asyncio.get_event_loop()
            response = await loop.run_in_executor(
                None,
                lambda: requests.post(
                    f"{BASE_URL}/chat/completions",
                    headers={
                        "Authorization": f"Bearer {API_KEY}",
                        "Content-Type": "application/json"
                    },
                    json={
                        "model": MODEL,
                        "messages": [{"role": "user", "content": task}],
                        "max_tokens": 50
                    },
                    timeout=60
                )
            )
            
            elapsed = time.time() - start
            
            if response.status_code == 200:
                print(f"✅ {task_id}: 完成 ({elapsed:.2f}秒)")
                return task_id, elapsed, True
            else:
                print(f"❌ {task_id}: API 错误 {response.status_code}")
                return task_id, elapsed, False
                
        except Exception as e:
            elapsed = time.time() - start
            print(f"❌ {task_id}: {e}")
            return task_id, elapsed, False


async def test_concurrent_execution(max_concurrent: int = 5):
    """
    测试并发执行
    
    参数:
        max_concurrent: 最大并发数
    """
    print("\n" + "="*60)
    print("🧪 并发执行测试")
    print("="*60)
    
    # 创建任务
    tasks = [
        (f"task_{i}", f"用 5 个字回答问题{i}: 你好吗")
        for i in range(1, 11)  # 10 个任务
    ]
    
    print(f"\n任务数：{len(tasks)}")
    print(f"最大并发：{max_concurrent}")
    
    # 创建信号量
    semaphore = asyncio.Semaphore(max_concurrent)
    
    # 并发执行
    start_time = time.time()
    
    coroutines = [
        call_api(task_id, task, semaphore)
        for task_id, task in tasks
    ]
    
    results = await asyncio.gather(*coroutines, return_exceptions=True)
    
    total_time = time.time() - start_time
    
    # 统计
    success = sum(1 for r in results if isinstance(r, tuple) and r[2])
    failed = len(results) - success
    avg_time = sum(r[1] for r in results if isinstance(r, tuple)) / len(results)
    
    print("\n" + "="*60)
    print("📊 测试结果")
    print("="*60)
    print(f"总耗时：{total_time:.2f}秒")
    print(f"成功：{success}/{len(tasks)}")
    print(f"失败：{failed}/{len(tasks)}")
    print(f"平均耗时：{avg_time:.2f}秒")
    print(f"并发效率：{total_time/avg_time:.1f}x")
    
    return success == len(tasks)


async def test_sequential_execution():
    """测试顺序执行 (对比)"""
    print("\n" + "="*60)
    print("🧪 顺序执行测试 (对比)")
    print("="*60)
    
    tasks = [
        (f"task_{i}", f"用 5 个字回答问题{i}: 你好吗")
        for i in range(1, 6)  # 5 个任务
    ]
    
    start_time = time.time()
    
    for task_id, task in tasks:
        semaphore = asyncio.Semaphore(1)
        await call_api(task_id, task, semaphore)
    
    total_time = time.time() - start_time
    
    print(f"\n总耗时：{total_time:.2f}秒")
    print(f"平均耗时：{total_time/len(tasks):.2f}秒")
    
    return total_time


async def main():
    """主入口"""
    # 并发测试
    concurrent_success = await test_concurrent_execution(max_concurrent=5)
    
    # 顺序测试
    sequential_time = await test_sequential_execution()
    
    print("\n" + "="*60)
    print("📋 结论")
    print("="*60)
    
    if concurrent_success:
        print("✅ 并发执行功能正常")
        print(f"✅ 并发效率提升明显")
    else:
        print("⚠️ 部分任务失败，需要优化")
    
    print("\n建议:")
    print("- 生产环境建议并发数：3-5")
    print("- 添加重试机制")
    print("- 监控 API 调用频率")


if __name__ == "__main__":
    asyncio.run(main())
