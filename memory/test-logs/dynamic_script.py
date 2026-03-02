#!/usr/bin/env python3
"""
动态生成的实用脚本 - 系统健康检查工具
用于多 Agent 系统自动化测试 TC008
"""

import subprocess
import json
from datetime import datetime

def check_system_health():
    """检查系统健康状态并返回报告"""
    report = {
        "timestamp": datetime.now().isoformat(),
        "status": "healthy",
        "metrics": {}
    }
    
    # 检查系统负载
    try:
        result = subprocess.run(["uptime"], capture_output=True, text=True)
        report["metrics"]["uptime"] = result.stdout.strip()
    except Exception as e:
        report["metrics"]["uptime"] = f"Error: {e}"
    
    # 检查内存
    try:
        result = subprocess.run(["free", "-h"], capture_output=True, text=True)
        report["metrics"]["memory"] = result.stdout.strip()
    except Exception as e:
        report["metrics"]["memory"] = f"Error: {e}"
    
    # 检查磁盘
    try:
        result = subprocess.run(["df", "-h", "/"], capture_output=True, text=True)
        report["metrics"]["disk"] = result.stdout.strip()
    except Exception as e:
        report["metrics"]["disk"] = f"Error: {e}"
    
    return report

def main():
    """主函数"""
    print("=" * 60)
    print("🔍 系统健康检查工具")
    print("=" * 60)
    
    report = check_system_health()
    
    print(f"\n📅 检查时间：{report['timestamp']}")
    print(f"\n📊 系统负载:")
    print(report['metrics']['uptime'])
    print(f"\n💾 内存状态:")
    print(report['metrics']['memory'])
    print(f"\n💿 磁盘状态:")
    print(report['metrics']['disk'])
    
    print("\n" + "=" * 60)
    print("✅ 检查完成")
    print("=" * 60)
    
    # 输出 JSON 格式报告
    print("\n📄 JSON 报告:")
    print(json.dumps(report, indent=2, ensure_ascii=False))

if __name__ == "__main__":
    main()
