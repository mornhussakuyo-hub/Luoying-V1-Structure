import platform

def get_disk_info():
    """获取系统磁盘信息"""
    print("系统磁盘信息报告")
    print("=" * 40)
    
    system_info = platform.uname()
    print(f"系统: {system_info.system} {system_info.release}")
    print(f"架构: {system_info.machine}")
    print(f"处理器: {system_info.processor}")
    
    # 提供通用建议
    print("\n💡 磁盘空间维护建议:")
    print("1. 定期清理临时文件")
    print("2. 删除不需要的应用程序")
    print("3. 清理下载文件夹")
    print("4. 使用磁盘清理工具")
    print("5. 考虑使用云存储")
    
    print("\n📊 建议保持至少15-20%的可用空间")
    print("=" * 40)
    
    return "如需详细磁盘信息，请在系统终端运行相关命令"

if __name__ == "__main__":
    result = get_disk_info()
    print(result)