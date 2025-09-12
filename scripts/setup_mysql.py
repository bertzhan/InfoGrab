#!/usr/bin/env python3
"""
MySQL数据库快速设置脚本
一键完成数据库初始化、表创建和测试
"""

import os
import sys
import subprocess
from pathlib import Path


def check_mysql_installed():
    """检查MySQL是否已安装"""
    try:
        result = subprocess.run(['mysql', '--version'], 
                              capture_output=True, text=True)
        if result.returncode == 0:
            print(f"✅ MySQL已安装: {result.stdout.strip()}")
            return True
        else:
            print("❌ MySQL未安装或不在PATH中")
            return False
    except FileNotFoundError:
        print("❌ MySQL未安装或不在PATH中")
        return False


def install_dependencies():
    """安装Python依赖"""
    print("📦 安装Python依赖...")
    try:
        subprocess.run([sys.executable, '-m', 'pip', 'install', '-r', 'requirements.txt'], 
                      check=True)
        print("✅ 依赖安装完成!")
        return True
    except subprocess.CalledProcessError as e:
        print(f"❌ 依赖安装失败: {e}")
        return False


def setup_database():
    """设置数据库"""
    print("🗄️ 设置数据库...")
    try:
        # 运行数据库配置工具
        result = subprocess.run([sys.executable, 'database_config.py'], 
                              capture_output=True, text=True)
        
        if result.returncode == 0:
            print("✅ 数据库设置完成!")
            print(result.stdout)
            return True
        else:
            print("❌ 数据库设置失败!")
            print(result.stderr)
            return False
    except Exception as e:
        print(f"❌ 数据库设置出错: {e}")
        return False


def run_tests():
    """运行测试"""
    print("🧪 运行集成测试...")
    try:
        result = subprocess.run([sys.executable, 'test_mysql_integration.py'], 
                              capture_output=True, text=True)
        
        print(result.stdout)
        if result.stderr:
            print("错误信息:", result.stderr)
        
        return result.returncode == 0
    except Exception as e:
        print(f"❌ 测试运行出错: {e}")
        return False


def show_usage_examples():
    """显示使用示例"""
    print("\n" + "="*60)
    print("🚀 使用示例")
    print("="*60)
    
    print("\n1. 单次爬取并存储到数据库:")
    print("   python run_spider.py https://example.com")
    
    print("\n2. 批量爬取:")
    print("   python batch_crawler.py sites_config.yaml")
    
    print("\n3. 查看数据库统计:")
    print("   python database_config.py")
    
    print("\n4. 环境变量配置示例:")
    print("   export MYSQL_HOST=localhost")
    print("   export MYSQL_PORT=3306")
    print("   export MYSQL_USER=root")
    print("   export MYSQL_PASSWORD=your_password")
    print("   export MYSQL_DATABASE=infograb_db")
    
    print("\n5. 数据库查询示例:")
    print("   mysql -u root -p infograb_db")
    print("   SELECT COUNT(*) FROM news_links;")
    print("   SELECT * FROM news_links ORDER BY created_at DESC LIMIT 10;")


def main():
    """主函数"""
    print("🚀 InfoGrab MySQL数据库快速设置")
    print("="*60)
    
    # 检查当前目录
    if not Path('requirements.txt').exists():
        print("❌ 请在InfoGrab项目根目录运行此脚本")
        sys.exit(1)
    
    steps = [
        ("检查MySQL安装", check_mysql_installed),
        ("安装Python依赖", install_dependencies),
        ("设置数据库", setup_database),
        ("运行集成测试", run_tests)
    ]
    
    for step_name, step_func in steps:
        print(f"\n🔍 {step_name}...")
        if not step_func():
            print(f"❌ {step_name}失败，请检查配置后重试")
            print("\n💡 故障排除:")
            print("  1. 确保MySQL服务正在运行")
            print("  2. 检查数据库用户权限")
            print("  3. 查看详细错误信息")
            sys.exit(1)
    
    print("\n🎉 MySQL数据库集成设置完成!")
    show_usage_examples()


if __name__ == '__main__':
    main()


