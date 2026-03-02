# 步骤 1

**任务**: 
请执行一次完整的系统诊断：

1. **系统资源分析**
   - 执行 uptime、free -h、df -h 命令
   - 分析 CPU、内存、磁盘使用趋势

2. **代码质量分析**
   - 扫描 core 目录所有.py 文件
   - 统计代码行数、函数数、类数
   - 识别代码复杂度最高的文件

3. **测试健康度分析**
   - 读取 /home/hung/.openclaw/workspace/multi-agent-system/memory/test-logs/automated-test.jsonl
   - 计算测试通过率趋势
   - 识别失败模式和频率

4. **Git 历史分析**
   - 分析最近 30 次提交
   - 识别开发热点模块
   - 评估开发活跃度

5. **生成综合报告**
   - 保存报告到 /home/hung/.openclaw/workspace/multi-agent-system/memory/test-logs/mega-diagnosis-20260303-0040.md
   - 包含所有分析结果和改进建议
   - 报告不少于 500 字

请逐步执行以上任务。


**状态**: completed

**结果**:

stdout:  00:47:40 up 5 days, 21:18,  1 user,  load average: 0.11, 0.14, 0.28

stderr: 
code: 0
stdout:                total        used        free      shared  buff/cache   available
内存：       15Gi       6.3Gi       1.9Gi       194Mi       7.3Gi       9.3Gi
交换：      2.0Gi       0.0Ki       2.0Gi

stderr: 
code: 0
stdout: 文件系统        大小  已用  可用 已用% 挂载点
tmpfs           1.6G  2.2M  1.6G    1% /run
/dev/sda3        98G   49G   45G   53% /
tmpfs           7.8G  113M  7.7G    2% /dev/shm
tmpfs           5.0M  4.0K  5.0M    1% /run/lock
/dev/sda2       512M  6.1M  506M    2% /boot/efi
tmpfs           1.6G  1.7M  1.6G    1% /run/user/1000
/dev/sr0        152M  152M     0  100% /media/hung/CDROM
/dev/sr1        4.7G  4.7G     0  100% /media/hung/Ubuntu 22.04.4 LTS amd64

stderr: 
code: 0