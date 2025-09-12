#!/usr/bin/env python3
"""
运行爬虫的便捷脚本
使用方法: 
  python run_spider.py <URL>                    # 智能自动判断模式（推荐）
  python run_spider.py <URL> --static           # 强制静态爬取
  python run_spider.py <URL> --js               # 强制JavaScript渲染爬取
  python run_spider.py <URL> --js --visible     # JavaScript渲染爬取（显示浏览器）
  python run_spider.py <URL> --js --wait 5      # JavaScript渲染爬取（等待5秒）
例如: 
  python run_spider.py https://example.com      # 智能模式
  python run_spider.py www.example.com --static # 强制静态
  python run_spider.py www.example.com --js     # 强制JavaScript
"""

import sys
import subprocess
import os
import argparse

# Add project root to path
sys.path.insert(0, os.path.dirname(os.path.abspath(__file__)))

from utils.url_utils import URLUtils
from config.settings import settings


def normalize_url(url):
    """Normalize URL by adding protocol if missing."""
    return URLUtils.normalize_url(url)


def main():
    parser = argparse.ArgumentParser(description='网页链接提取器 - 智能自动判断模式')
    parser.add_argument('url', help='要爬取的网页URL')
    parser.add_argument('--static', action='store_true', help='强制使用静态爬取模式')
    parser.add_argument('--js', action='store_true', help='强制使用JavaScript渲染模式')
    parser.add_argument('--visible', action='store_true', help='显示浏览器窗口（仅在使用--js时有效）')
    parser.add_argument('--wait', type=int, default=settings.DEFAULT_WAIT_TIME, help=f'JavaScript加载等待时间（秒，默认{settings.DEFAULT_WAIT_TIME}秒）')
    parser.add_argument('--no-titles', action='store_true', help='禁用自动获取空链接的title（默认启用）')
    
    args = parser.parse_args()
    
    url = normalize_url(args.url)
    
    # 确保在项目根目录
    project_dir = os.path.dirname(os.path.abspath(__file__))
    os.chdir(project_dir)
    
    # 选择爬虫类型
    if args.static and args.js:
        print("❌ 错误：不能同时指定 --static 和 --js 参数")
        sys.exit(1)
    elif args.static:
        spider_name = 'link_extractor'
        print(f"🔧 强制使用静态爬取模式: {url}")
    elif args.js:
        spider_name = 'js_link_extractor'
        print(f"🚀 强制使用JavaScript渲染模式: {url}")
        print("注意：首次运行会自动下载ChromeDriver，可能需要一些时间")
    else:
        spider_name = 'smart_link_extractor'
        print(f"🧠 智能自动判断模式: {url}")
        print("将自动检测页面类型并选择最适合的爬取方式")
    
    # 构建scrapy命令
    cmd = [
        'scrapy', 'crawl', spider_name,
        '-a', f'url={url}'
    ]
    
    # 添加title获取控制参数
    fetch_titles = not args.no_titles
    cmd.extend(['-a', f'fetch_titles={fetch_titles}'])
    
    if args.js or spider_name == 'js_link_extractor':
        cmd.extend(['-a', f'wait_time={args.wait}'])
        cmd.extend(['-a', f'headless={not args.visible}'])
    
    print("运行命令:", ' '.join(cmd))
    print("-" * 50)
    
    try:
        subprocess.run(cmd, check=True)
        print("-" * 50)
        print("✅ 爬取完成！结果已保存到MySQL数据库")
    except subprocess.CalledProcessError as e:
        print(f"❌ 爬取失败: {e}")
        sys.exit(1)
    except KeyboardInterrupt:
        print("\n⏹️ 爬取被用户中断")
        sys.exit(1)


if __name__ == '__main__':
    main()
