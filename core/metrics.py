#!/usr/bin/env python3
"""
系统监控指标

提供 Prometheus 格式的监控指标导出
"""

import json
import os
import time
from pathlib import Path
from datetime import datetime
from typing import Dict, Any


class MetricsCollector:
    """指标收集器"""
    
    def __init__(self, workspace_dir: str = None):
        self.workspace_dir = Path(workspace_dir) if workspace_dir else Path("/home/hung/.openclaw/workspace")
        self.metrics_dir = self.workspace_dir / "multi-agent-system" / "memory" / "metrics"
        self.metrics_dir.mkdir(parents=True, exist_ok=True)
        
        # 指标数据
        self.counters: Dict[str, int] = {}
        self.gauges: Dict[str, float] = {}
        self.histograms: Dict[str, list] = {}
        self.start_time = time.time()
    
    def inc_counter(self, name: str, value: int = 1):
        """增加计数器"""
        self.counters[name] = self.counters.get(name, 0) + value
    
    def set_gauge(self, name: str, value: float):
        """设置仪表值"""
        self.gauges[name] = value
    
    def observe_histogram(self, name: str, value: float):
        """观察直方图"""
        if name not in self.histograms:
            self.histograms[name] = []
        self.histograms[name].append(value)
    
    def get_uptime(self) -> float:
        """获取运行时间"""
        return time.time() - self.start_time
    
    def export_prometheus(self) -> str:
        """导出 Prometheus 格式"""
        lines = []
        
        # 计数器
        for name, value in self.counters.items():
            lines.append(f"mas_{name} {value}")
        
        # 仪表
        for name, value in self.gauges.items():
            lines.append(f"mas_{name} {value}")
        
        # 直方图
        for name, values in self.histograms.items():
            if values:
                avg = sum(values) / len(values)
                lines.append(f"mas_{name}_count {len(values)}")
                lines.append(f"mas_{name}_sum {sum(values)}")
                lines.append(f"mas_{name}_avg {avg}")
        
        # 系统信息
        lines.append(f"mas_uptime_seconds {self.get_uptime()}")
        lines.append(f"mas_timestamp {time.time()}")
        
        return "\n".join(lines)
    
    def save_metrics(self):
        """保存指标到文件"""
        timestamp = datetime.now().strftime("%Y%m%d_%H%M%S")
        metrics_file = self.metrics_dir / f"metrics_{timestamp}.json"
        
        data = {
            "timestamp": datetime.now().isoformat(),
            "uptime": self.get_uptime(),
            "counters": self.counters,
            "gauges": self.gauges,
            "histograms": {k: {"count": len(v), "sum": sum(v), "avg": sum(v)/len(v) if v else 0} 
                          for k, v in self.histograms.items()}
        }
        
        with open(metrics_file, 'w', encoding='utf-8') as f:
            json.dump(data, f, indent=2, ensure_ascii=False)
        
        # 也保存 Prometheus 格式
        prom_file = self.metrics_dir / f"metrics_{timestamp}.prom"
        with open(prom_file, 'w', encoding='utf-8') as f:
            f.write(self.export_prometheus())
    
    def get_system_metrics(self) -> Dict[str, Any]:
        """获取系统指标"""
        import psutil
        
        return {
            "cpu_percent": psutil.cpu_percent(),
            "memory_percent": psutil.virtual_memory().percent,
            "disk_usage": psutil.disk_usage(str(self.workspace_dir)).percent,
            "process_count": len(psutil.pids())
        }


# ========== 全局指标收集器 ==========

_metrics_collector = None

def get_collector() -> MetricsCollector:
    """获取指标收集器"""
    global _metrics_collector
    if _metrics_collector is None:
        _metrics_collector = MetricsCollector()
    return _metrics_collector


# ========== 装饰器 ==========

def track_execution(metric_name: str = None):
    """
    跟踪函数执行
    
    用法:
        @track_execution("my_function")
        def my_function():
            ...
    """
    def decorator(func):
        import functools
        
        @functools.wraps(func)
        def wrapper(*args, **kwargs):
            name = metric_name or func.__name__
            collector = get_collector()
            
            start = time.time()
            collector.inc_counter(f"{name}_calls")
            
            try:
                result = func(*args, **kwargs)
                collector.inc_counter(f"{name}_success")
                return result
            except Exception as e:
                collector.inc_counter(f"{name}_errors")
                raise
            finally:
                elapsed = time.time() - start
                collector.observe_histogram(f"{name}_duration", elapsed)
        
        return wrapper
    return decorator


# ========== CLI ==========

def cmd_status():
    """显示指标状态"""
    print("\n" + "="*60)
    print("📊 系统监控指标")
    print("="*60)
    
    collector = get_collector()
    
    # 系统指标
    try:
        system = collector.get_system_metrics()
        print("\n系统资源:")
        print(f"  CPU: {system['cpu_percent']:.1f}%")
        print(f"  内存：{system['memory_percent']:.1f}%")
        print(f"  磁盘：{system['disk_usage']:.1f}%")
    except:
        print("\n系统资源：无法获取")
    
    # 应用指标
    print("\n应用指标:")
    print(f"  运行时间：{collector.get_uptime():.0f}秒")
    print(f"  计数器：{len(collector.counters)} 个")
    print(f"  仪表：{len(collector.gauges)} 个")
    print(f"  直方图：{len(collector.histograms)} 个")
    
    if collector.counters:
        print("\n计数器:")
        for name, value in list(collector.counters.items())[:5]:
            print(f"  {name}: {value}")
    
    print("\n" + "="*60)


def cmd_export():
    """导出指标"""
    collector = get_collector()
    collector.save_metrics()
    
    print("\n" + "="*60)
    print("✅ 指标已导出")
    print("="*60)
    print(f"目录：{collector.metrics_dir}")
    
    # 显示最新指标文件
    metrics_files = sorted(collector.metrics_dir.glob("metrics_*.json"))
    if metrics_files:
        latest = metrics_files[-1]
        print(f"最新文件：{latest.name}")
        
        with open(latest, 'r', encoding='utf-8') as f:
            data = json.load(f)
        
        print(f"\n运行时间：{data.get('uptime', 0):.0f}秒")
        print(f"计数器：{len(data.get('counters', {}))} 个")


def main():
    """主入口"""
    import sys
    
    if len(sys.argv) < 2:
        cmd_status()
        return
    
    command = sys.argv[1]
    
    if command == "status":
        cmd_status()
    elif command == "export":
        cmd_export()
    else:
        print(f"未知命令：{command}")
        print("用法：python3 -m core.metrics [status|export]")


if __name__ == "__main__":
    main()
