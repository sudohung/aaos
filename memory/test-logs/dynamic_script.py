#!/usr/bin/env python3
"""
系统健康监控脚本 - 动态生成
用途：快速检查系统关键指标并输出健康报告
"""

import subprocess
import json
from datetime import datetime

def run_cmd(cmd):
    """执行 shell 命令并返回输出"""
    result = subprocess.run(cmd, shell=True, capture_output=True, text=True)
    return result.stdout.strip()

def check_system_health():
    """检查系统健康状态"""
    print("=" * 60)
    print("🦞 系统健康检查报告")
    print(f"时间：{datetime.now().strftime('%Y-%m-%d %H:%M:%S')}")
    print("=" * 60)
    
    # 1. 负载检查
    uptime_output = run_cmd("uptime")
    load_avg = uptime_output.split("load average:")[1].strip() if "load average:" in uptime_output else "N/A"
    print(f"\n📊 系统负载：{load_avg}")
    
    # 2. 内存检查
    free_output = run_cmd("free -h | grep Mem")
    print(f"💾 内存状态：{free_output}")
    
    # 3. 磁盘检查
    df_output = run_cmd("df -h / | tail -1")
    print(f"💿 磁盘状态：{df_output}")
    
    # 4. 进程数
    proc_count = run_cmd("ps aux | wc -l")
    print(f"🔄 进程数量：{proc_count}")
    
    # 5. 运行时间
    uptime_days = run_cmd("uptime -p")
    print(f"⏱️  运行时间：{uptime_days}")
    
    print("\n" + "=" * 60)
    print("✅ 检查完成")
    print("=" * 60)

if __name__ == "__main__":
    check_system_health()
