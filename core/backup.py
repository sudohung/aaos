#!/usr/bin/env python3
"""
数据备份工具

定期备份重要数据
"""

import json
import shutil
import tarfile
from pathlib import Path
from datetime import datetime
from typing import Optional


class BackupManager:
    """备份管理器"""
    
    def __init__(self, workspace_dir: str = None):
        self.workspace_dir = Path(workspace_dir) if workspace_dir else Path("/home/hung/.openclaw/workspace")
        self.project_dir = self.workspace_dir / "multi-agent-system"
        self.backup_dir = self.project_dir / "backups"
        self.backup_dir.mkdir(parents=True, exist_ok=True)
        
        # 要备份的目录
        self.data_dirs = [
            "memory/tasks",
            "memory/agents",
            "memory/shared",
            "memory/context_snapshots",
            "config"
        ]
    
    def create_backup(self, name: str = None) -> Path:
        """
        创建备份
        
        参数:
            name: 备份名称 (可选，默认使用时间戳)
        
        返回:
            备份文件路径
        """
        if not name:
            timestamp = datetime.now().strftime("%Y%m%d_%H%M%S")
            name = f"backup_{timestamp}"
        
        backup_file = self.backup_dir / f"{name}.tar.gz"
        
        print(f"\n📦 创建备份：{name}")
        
        # 创建 tar.gz 文件
        with tarfile.open(backup_file, "w:gz") as tar:
            for data_dir in self.data_dirs:
                source_path = self.project_dir / data_dir
                
                if source_path.exists():
                    print(f"   添加：{data_dir}")
                    tar.add(source_path, arcname=data_dir)
                else:
                    print(f"   跳过：{data_dir} (不存在)")
        
        # 创建备份元数据
        metadata = {
            "name": name,
            "timestamp": datetime.now().isoformat(),
            "source_dir": str(self.project_dir),
            "backed_up_dirs": self.data_dirs,
            "backup_file": str(backup_file),
            "backup_size": backup_file.stat().st_size
        }
        
        metadata_file = self.backup_dir / f"{name}.json"
        with open(metadata_file, 'w', encoding='utf-8') as f:
            json.dump(metadata, f, indent=2, ensure_ascii=False)
        
        print(f"✅ 备份完成：{backup_file}")
        print(f"   大小：{backup_file.stat().st_size / 1024:.2f} KB")
        
        return backup_file
    
    def list_backups(self) -> list:
        """列出所有备份"""
        backups = []
        
        for backup_file in sorted(self.backup_dir.glob("backup_*.tar.gz")):
            metadata_file = backup_file.with_suffix(".json")
            
            if metadata_file.exists():
                with open(metadata_file, 'r', encoding='utf-8') as f:
                    metadata = json.load(f)
                backups.append(metadata)
            else:
                backups.append({
                    "name": backup_file.stem,
                    "file": str(backup_file),
                    "size": backup_file.stat().st_size,
                    "timestamp": "未知"
                })
        
        return backups
    
    def restore_backup(self, backup_name: str, dry_run: bool = False) -> bool:
        """
        恢复备份
        
        参数:
            backup_name: 备份名称
            dry_run: 是否只预览不实际恢复
        
        返回:
            是否成功
        """
        backup_file = self.backup_dir / f"{backup_name}.tar.gz"
        
        if not backup_file.exists():
            print(f"❌ 备份不存在：{backup_name}")
            return False
        
        print(f"\n🔄 恢复备份：{backup_name}")
        
        if dry_run:
            print("   [预览模式] 不会实际恢复")
        
        try:
            with tarfile.open(backup_file, "r:gz") as tar:
                members = tar.getmembers()
                
                print(f"   包含 {len(members)} 个文件/目录:")
                
                for member in members[:10]:  # 显示前 10 个
                    print(f"     - {member.name}")
                
                if len(members) > 10:
                    print(f"     ... 还有 {len(members) - 10} 个")
                
                if not dry_run:
                    print("\n   正在恢复...")
                    tar.extractall(path=self.project_dir)
                    print("   ✅ 恢复完成")
            
            return True
            
        except Exception as e:
            print(f"   ❌ 恢复失败：{e}")
            return False
    
    def cleanup_old_backups(self, keep_days: int = 7, keep_count: int = 10):
        """
        清理旧备份
        
        参数:
            keep_days: 保留天数
            keep_count: 保留数量
        """
        print(f"\n🧹 清理旧备份 (保留{keep_days}天或{keep_count}个)")
        
        backups = self.list_backups()
        
        if len(backups) <= keep_count:
            print("   无需清理")
            return
        
        # 删除多余的备份
        to_delete = backups[:-keep_count]
        
        for backup in to_delete:
            backup_file = Path(backup["file"])
            metadata_file = backup_file.with_suffix(".json")
            
            print(f"   删除：{backup['name']}")
            
            if backup_file.exists():
                backup_file.unlink()
            if metadata_file.exists():
                metadata_file.unlink()
        
        print(f"   ✅ 清理完成 (删除了 {len(to_delete)} 个备份)")
    
    def get_backup_stats(self) -> dict:
        """获取备份统计"""
        backups = self.list_backups()
        
        if not backups:
            return {
                "total": 0,
                "total_size": 0,
                "oldest": None,
                "newest": None
            }
        
        total_size = sum(b.get("size", b.get("backup_size", 0)) for b in backups)
        
        return {
            "total": len(backups),
            "total_size": total_size,
            "oldest": backups[0]["name"] if backups else None,
            "newest": backups[-1]["name"] if backups else None
        }


# ========== CLI ==========

def cmd_backup():
    """创建备份"""
    manager = BackupManager()
    manager.create_backup()


def cmd_list():
    """列出备份"""
    manager = BackupManager()
    backups = manager.list_backups()
    
    print("\n" + "="*60)
    print("📋 备份列表")
    print("="*60)
    
    if not backups:
        print("   暂无备份")
        return
    
    for i, backup in enumerate(backups[-10:], 1):  # 最近 10 个
        name = backup.get("name", backup.get("backup_name", "未知"))
        timestamp = backup.get("timestamp", "未知")
        size = backup.get("size", backup.get("backup_size", 0))
        
        print(f"   {i}. {name}")
        print(f"      时间：{timestamp}")
        print(f"      大小：{size / 1024:.2f} KB")
    
    # 统计
    stats = manager.get_backup_stats()
    print(f"\n总计：{stats['total']} 个备份")
    print(f"总大小：{stats['total_size'] / 1024:.2f} KB")


def cmd_restore(backup_name: str):
    """恢复备份"""
    manager = BackupManager()
    
    # 先预览
    print("预览模式:")
    manager.restore_backup(backup_name, dry_run=True)
    
    # 确认
    print("\n⚠️  恢复将覆盖现有数据")
    response = input("确认恢复？(y/N): ")
    
    if response.lower() == 'y':
        manager.restore_backup(backup_name, dry_run=False)
    else:
        print("已取消")


def cmd_cleanup():
    """清理旧备份"""
    manager = BackupManager()
    manager.cleanup_old_backups(keep_days=7, keep_count=10)


def cmd_status():
    """备份状态"""
    manager = BackupManager()
    stats = manager.get_backup_stats()
    
    print("\n" + "="*60)
    print("📊 备份状态")
    print("="*60)
    
    print(f"备份数：{stats['total']}")
    print(f"总大小：{stats['total_size'] / 1024:.2f} KB")
    print(f"最早备份：{stats['oldest'] or '无'}")
    print(f"最新备份：{stats['newest'] or '无'}")


def cmd_help():
    """帮助"""
    print("""
备份管理工具

用法:
    python3 -m core.backup <命令> [参数]

命令:
    backup     创建备份
    list       列出备份
    restore    恢复备份
    cleanup    清理旧备份
    status     备份状态
    help       显示帮助

示例:
    python3 -m core.backup backup
    python3 -m core.backup list
    python3 -m core.backup restore backup_20260301_120000
    python3 -m core.backup cleanup
""")


def main():
    """主入口"""
    import sys
    
    if len(sys.argv) < 2:
        cmd_help()
        return
    
    command = sys.argv[1]
    
    if command == "backup":
        cmd_backup()
    elif command == "list":
        cmd_list()
    elif command == "restore":
        if len(sys.argv) < 3:
            print("❌ 请提供备份名称")
            return
        cmd_restore(sys.argv[2])
    elif command == "cleanup":
        cmd_cleanup()
    elif command == "status":
        cmd_status()
    elif command == "help":
        cmd_help()
    else:
        print(f"❌ 未知命令：{command}")
        cmd_help()


if __name__ == "__main__":
    main()
