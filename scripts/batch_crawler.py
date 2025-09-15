#!/usr/bin/env python3
"""
批量爬取脚本
从配置文件读取网站列表，批量执行爬取任务
"""

import json
import yaml
import os
import sys
import subprocess
import time
from datetime import datetime
from pathlib import Path


def load_config(config_file):
    """加载YAML配置文件"""
    config_path = Path(config_file)
    
    if not config_path.exists():
        print(f"❌ 配置文件不存在: {config_file}")
        sys.exit(1)
    
    # 检查文件扩展名
    if config_path.suffix.lower() not in ['.yaml', '.yml']:
        print(f"❌ 只支持YAML格式的配置文件 (.yaml 或 .yml)")
        sys.exit(1)
    
    try:
        with open(config_path, 'r', encoding='utf-8') as f:
            config = yaml.safe_load(f)
        
        print(f"✅ 成功加载YAML配置文件: {config_file}")
        return config
        
    except Exception as e:
        print(f"❌ 加载配置文件失败: {e}")
        sys.exit(1)


def normalize_url(url):
    """标准化URL"""
    if not url.startswith(('http://', 'https://')):
        url = 'https://' + url
    return url


def run_single_crawl(site_config, global_settings):
    """执行单个网站的爬取"""
    name = site_config.get('name', 'Unknown')
    url = normalize_url(site_config.get('url', ''))
    mode = site_config.get('mode', 'smart')
    description = site_config.get('description', '')
    wait_time = site_config.get('wait_time', global_settings.get('wait_time', 3))
    
    print(f"\n{'='*60}")
    print(f"🌐 开始爬取: {name}")
    print(f"📝 描述: {description}")
    print(f"🔗 URL: {url}")
    print(f"⚙️ 模式: {mode}")
    print(f"{'='*60}")
    
    # 构建命令
    cmd = ['python', 'run_spider.py', url]
    
    # 添加模式参数
    if mode == 'static':
        cmd.append('--static')
    elif mode == 'js':
        cmd.append('--js')
        if wait_time != 3:
            cmd.extend(['--wait', str(wait_time)])
    
    # 添加全局设置
    if not global_settings.get('fetch_titles', True):
        cmd.append('--no-titles')
    
    # 获取项目根目录的绝对路径
    project_root = Path(__file__).parent.parent.absolute()
    run_spider_path = project_root / 'run_spider.py'
    
    # 修改命令，使用绝对路径
    cmd[1] = str(run_spider_path)
    
    # 初始化result变量
    result = None
    
    try:
        print(f"🚀 执行命令: {' '.join(cmd)}")
        print("-" * 40)
        
        start_time = time.time()
        # 在项目根目录执行命令，但输出到指定目录
        result = subprocess.run(
            cmd, 
            capture_output=True, 
            text=True, 
            timeout=300,
            cwd=str(project_root)
        )
        end_time = time.time()
        
        duration = end_time - start_time
        
        if result.returncode == 0:
            print(f"✅ 爬取成功！耗时: {duration:.2f}秒")
            print("📊 数据已保存到MySQL数据库")
                
        else:
            print(f"❌ 爬取失败！耗时: {duration:.2f}秒")
            print("错误信息:", result.stderr[-200:])
            
    except subprocess.TimeoutExpired:
        print("⏰ 爬取超时（5分钟）")
        return False
    except Exception as e:
        print(f"❌ 爬取出错: {e}")
        return False
    
    # 只有在result被成功定义时才检查returncode
    return result is not None and result.returncode == 0


def main():
    """主函数"""
    print("🚀 InfoGrab 批量爬取工具")
    print("=" * 60)
    
    # 解析命令行参数
    if len(sys.argv) < 2 or sys.argv[1] in ['-h', '--help']:
        print("使用方法:")
        print("  python batch_crawler.py <配置文件>")
        print("  python batch_crawler.py sites_config.yaml")
        print("")
        print("示例:")
        print("  python batch_crawler.py sites_config.yaml")
        print("  python batch_crawler.py my_sites.yaml")
        print("")
        print("支持的配置文件格式:")
        print("  - YAML (.yaml, .yml)")
        sys.exit(0 if len(sys.argv) >= 2 and sys.argv[1] in ['-h', '--help'] else 1)
    
    config_file = sys.argv[1]
    
    # 加载配置
    config = load_config(config_file)
    
    # 获取配置
    sites = config.get('sites', [])
    global_settings = config.get('global_settings', {})
    
    if not sites:
        print("❌ 配置文件中没有找到网站列表")
        sys.exit(1)
    
    print(f"📋 找到 {len(sites)} 个网站配置")
    
    # 统计信息
    success_count = 0
    total_count = len(sites)
    start_time = time.time()
    
    # 执行批量爬取
    for i, site_config in enumerate(sites, 1):
        print(f"\n🔄 进度: {i}/{total_count}")
        
        success = run_single_crawl(site_config, global_settings)
        if success:
            success_count += 1
        
        # 如果不是最后一个，等待一下
        if i < total_count:
            print("\n⏳ 等待3秒后继续下一个...")
            time.sleep(3)
    
    # 输出总结
    total_time = time.time() - start_time
    print(f"\n{'='*60}")
    print("🎉 批量爬取完成！")
    print(f"📊 统计信息:")
    print(f"  - 总网站数: {total_count}")
    print(f"  - 成功数: {success_count}")
    print(f"  - 失败数: {total_count - success_count}")
    print(f"  - 总耗时: {total_time:.2f}秒")
    print(f"  - 平均耗时: {total_time/total_count:.2f}秒/网站")
    print("📊 所有数据已保存到MySQL数据库")


if __name__ == '__main__':
    main()
