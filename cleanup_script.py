#!/usr/bin/env python3
# -*- coding: utf-8 -*-
"""
文件清理脚本
功能：扫描目录、识别过期文件、删除过期文件、记录清理日志
"""

import os
import sys
import logging
import argparse
from datetime import datetime, timedelta
from pathlib import Path
from typing import List, Tuple


class FileCleanupManager:
    """文件清理管理器"""
    
    def __init__(self, target_dir: str, expire_days: int = 30, 
                 file_patterns: List[str] = None, dry_run: bool = False):
        """
        初始化清理管理器
        
        Args:
            target_dir: 目标目录路径
            expire_days: 文件过期天数（默认30天）
            file_patterns: 文件匹配模式列表（默认匹配所有文件）
            dry_run: 是否仅模拟运行（不实际删除）
        """
        self.target_dir = Path(target_dir)
        self.expire_days = expire_days
        self.file_patterns = file_patterns or ['*']
        self.dry_run = dry_run
        self.deleted_files = []
        self.skipped_files = []
        self.error_files = []
        
        # 配置日志
        self._setup_logging()
    
    def _setup_logging(self):
        """配置日志记录器"""
        log_dir = self.target_dir / 'cleanup_logs'
        log_dir.mkdir(exist_ok=True)
        
        log_file = log_dir / f"cleanup_{datetime.now().strftime('%Y%m%d_%H%M%S')}.log"
        
        # 创建日志记录器
        self.logger = logging.getLogger('FileCleanup')
        self.logger.setLevel(logging.INFO)
        
        # 清除现有处理器
        self.logger.handlers.clear()
        
        # 文件处理器
        file_handler = logging.FileHandler(log_file, encoding='utf-8')
        file_handler.setLevel(logging.INFO)
        
        # 控制台处理器
        console_handler = logging.StreamHandler(sys.stdout)
        console_handler.setLevel(logging.INFO)
        
        # 日志格式
        formatter = logging.Formatter(
            '%(asctime)s - %(levelname)s - %(message)s',
            datefmt='%Y-%m-%d %H:%M:%S'
        )
        file_handler.setFormatter(formatter)
        console_handler.setFormatter(formatter)
        
        self.logger.addHandler(file_handler)
        self.logger.addHandler(console_handler)
        
        self.log_file = log_file
    
    def scan_directory(self) -> List[Path]:
        """
        扫描目录获取所有文件
        
        Returns:
            文件路径列表
        """
        self.logger.info(f"开始扫描目录：{self.target_dir}")
        
        all_files = []
        for pattern in self.file_patterns:
            files = list(self.target_dir.glob(pattern))
            # 过滤掉子目录和日志目录
            files = [f for f in files if f.is_file() and 'cleanup_logs' not in str(f)]
            all_files.extend(files)
        
        self.logger.info(f"扫描完成，共找到 {len(all_files)} 个文件")
        return all_files
    
    def check_file_expired(self, file_path: Path) -> Tuple[bool, float]:
        """
        检查文件是否过期
        
        Args:
            file_path: 文件路径
            
        Returns:
            (是否过期, 文件年龄天数)
        """
        try:
            mtime = file_path.stat().st_mtime
            file_date = datetime.fromtimestamp(mtime)
            age_days = (datetime.now() - file_date).days
            is_expired = age_days >= self.expire_days
            
            return is_expired, age_days
        except Exception as e:
            self.logger.error(f"检查文件 {file_path} 时出错：{e}")
            self.error_files.append((str(file_path), str(e)))
            return False, 0
    
    def delete_file(self, file_path: Path) -> bool:
        """
        删除文件
        
        Args:
            file_path: 文件路径
            
        Returns:
            是否删除成功
        """
        if self.dry_run:
            self.logger.info(f"[模拟] 将删除文件：{file_path}")
            self.deleted_files.append((str(file_path), "dry_run"))
            return True
        
        try:
            file_path.unlink()
            self.logger.info(f"已删除文件：{file_path}")
            self.deleted_files.append((str(file_path), "success"))
            return True
        except Exception as e:
            self.logger.error(f"删除文件 {file_path} 失败：{e}")
            self.error_files.append((str(file_path), str(e)))
            return False
    
    def cleanup(self) -> dict:
        """
        执行清理操作
        
        Returns:
            清理结果统计
        """
        self.logger.info("=" * 60)
        self.logger.info("开始执行文件清理任务")
        self.logger.info(f"目标目录：{self.target_dir}")
        self.logger.info(f"过期天数：{self.expire_days} 天")
        self.logger.info(f"模拟运行：{self.dry_run}")
        self.logger.info("=" * 60)
        
        # 扫描目录
        files = self.scan_directory()
        
        if not files:
            self.logger.info("未找到任何文件")
            return self._get_summary()
        
        # 检查并删除过期文件
        for file_path in files:
            is_expired, age_days = self.check_file_expired(file_path)
            
            if is_expired:
                self.logger.info(f"文件过期 ({age_days} 天): {file_path}")
                self.delete_file(file_path)
            else:
                self.logger.debug(f"文件未过期 ({age_days} 天): {file_path}")
                self.skipped_files.append((str(file_path), age_days))
        
        # 记录总结
        self._log_summary()
        
        return self._get_summary()
    
    def _log_summary(self):
        """记录清理总结"""
        self.logger.info("=" * 60)
        self.logger.info("清理任务完成")
        self.logger.info(f"删除文件数：{len(self.deleted_files)}")
        self.logger.info(f"跳过文件数：{len(self.skipped_files)}")
        self.logger.info(f"错误文件数：{len(self.error_files)}")
        self.logger.info(f"日志文件：{self.log_file}")
        self.logger.info("=" * 60)
    
    def _get_summary(self) -> dict:
        """获取清理总结"""
        return {
            'deleted': len(self.deleted_files),
            'skipped': len(self.skipped_files),
            'errors': len(self.error_files),
            'deleted_files': self.deleted_files,
            'skipped_files': self.skipped_files,
            'error_files': self.error_files,
            'log_file': str(self.log_file)
        }


def main():
    """主函数"""
    parser = argparse.ArgumentParser(
        description='文件清理脚本 - 扫描目录、识别过期文件、删除过期文件、记录清理日志'
    )
    parser.add_argument(
        '-d', '--directory',
        type=str,
        default='/home/hung/.openclaw/workspace/multi-agent-system/memory/test-logs',
        help='目标目录路径'
    )
    parser.add_argument(
        '-e', '--expire-days',
        type=int,
        default=30,
        help='文件过期天数（默认30天）'
    )
    parser.add_argument(
        '-p', '--patterns',
        type=str,
        nargs='+',
        default=['*.txt', '*.md', '*.log'],
        help='文件匹配模式（默认：*.txt *.md *.log）'
    )
    parser.add_argument(
        '--dry-run',
        action='store_true',
        help='模拟运行，不实际删除文件'
    )
    parser.add_argument(
        '-v', '--verbose',
        action='store_true',
        help='显示详细信息'
    )
    
    args = parser.parse_args()
    
    # 验证目录是否存在
    if not os.path.exists(args.directory):
        print(f"错误：目录不存在 - {args.directory}")
        sys.exit(1)
    
    # 创建清理管理器并执行
    manager = FileCleanupManager(
        target_dir=args.directory,
        expire_days=args.expire_days,
        file_patterns=args.patterns,
        dry_run=args.dry_run
    )
    
    if args.verbose:
        manager.logger.setLevel(logging.DEBUG)
    
    result = manager.cleanup()
    
    # 返回退出码
    if result['errors'] > 0:
        sys.exit(1)
    sys.exit(0)


if __name__ == '__main__':
    main()
