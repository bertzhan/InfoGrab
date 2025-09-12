#!/usr/bin/env python3
"""
新闻数据导出为Markdown格式脚本
从MySQL数据库中导出最近指定小时的新闻数据，保存为美观的Markdown格式
"""

import sys
import os
import argparse
from datetime import datetime, timedelta

# Add project root directory to Python path
sys.path.insert(0, os.path.dirname(os.path.dirname(os.path.abspath(__file__))))

from config import DatabaseConfig
from utils.text_utils import TextUtils
from utils.url_utils import URLUtils


def get_news_data(hours=168):
    """Get news data from database for the last specified hours"""
    db_config = DatabaseConfig()
    
    try:
        connection = db_config.get_connection()
        cursor = connection.cursor()
        
        # Calculate date range
        end_date = datetime.now()
        start_date = end_date - timedelta(hours=hours)
        
        # Query SQL
        sql = """
        SELECT url, text, source, source_url, created_at, updated_at
        FROM news_links 
        WHERE created_at >= %s AND created_at <= %s
        ORDER BY created_at DESC, source, text
        """
        
        cursor.execute(sql, (start_date, end_date))
        results = cursor.fetchall()
        
        cursor.close()
        connection.close()
        
        print(f"✅ Successfully retrieved {len(results)} news items")
        print(f"📅 Time range: {start_date.strftime('%Y-%m-%d %H:%M:%S')} to {end_date.strftime('%Y-%m-%d %H:%M:%S')}")
        
        return results
        
    except Exception as e:
        print(f"❌ Failed to get news data: {e}")
        return []


def deduplicate_by_title(news_data):
    """Remove duplicates based on title"""
    return TextUtils.deduplicate_by_title(news_data)


def format_markdown(news_data, hours):
    """Format news data as beautiful Markdown"""
    return TextUtils.format_markdown_content(news_data, hours)


def save_markdown(content, hours, output_dir="./InfoLog/log"):
    """保存Markdown文件到按年月组织的目录结构"""
    # 获取当前日期
    now = datetime.now()
    year = now.strftime('%Y')
    month = now.strftime('%Y%m')
    
    # 构建完整的输出路径: InfoLog/log/2025/202509
    full_output_dir = os.path.join(output_dir, year, month)
    
    # 创建输出目录（包括所有必要的父目录）
    os.makedirs(full_output_dir, exist_ok=True)
    
    # 生成文件名
    timestamp = now.strftime('%Y-%m-%d')
    filename = f"{timestamp} 今日关注.md"
    filepath = os.path.join(full_output_dir, filename)
    
    try:
        with open(filepath, 'w', encoding='utf-8') as f:
            f.write(content)
        
        print(f"✅ Markdown文件已保存: {filepath}")
        return filepath
        
    except Exception as e:
        print(f"❌ 保存文件失败: {e}")
        return None


def main():
    """主函数"""
    parser = argparse.ArgumentParser(
        description='从MySQL数据库导出最近指定小时的新闻数据为美观的Markdown格式',
        formatter_class=argparse.RawDescriptionHelpFormatter,
        epilog="""
示例:
  python export_news_to_markdown.py 168        # 导出最近168小时(7天)的新闻到InfoLog/log/2025/202509/（自动去重）
  python export_news_to_markdown.py 720        # 导出最近720小时(30天)的新闻到InfoLog/log/2025/202509/（自动去重）
  python export_news_to_markdown.py 24 -o ./my_exports  # 导出最近24小时的新闻到指定目录
  python export_news_to_markdown.py 168 --no-dedup  # 导出最近168小时的新闻，禁用去重
  python export_news_to_markdown.py 168 --preview  # 预览模式，查看统计信息
        """
    )
    
    parser.add_argument('hours', type=int, help='导出最近多少小时的新闻数据')
    parser.add_argument('-o', '--output', default='./InfoLog/log', 
                       help='输出目录 (默认: ./InfoLog/log，文件将按年月组织)')
    parser.add_argument('--preview', action='store_true', 
                       help='预览模式，只显示统计信息，不生成文件')
    parser.add_argument('--no-dedup', action='store_true', 
                       help='禁用标题去重功能')
    
    args = parser.parse_args()
    
    if args.hours <= 0:
        print("❌ 小时数必须大于0")
        sys.exit(1)
    
    print("🚀 新闻数据导出工具 (Markdown格式)")
    print("=" * 50)
    print(f"📅 导出范围: 最近 {args.hours} 小时")
    print(f"📁 输出目录: {args.output}")
    print()
    
    # 获取新闻数据
    news_data = get_news_data(args.hours)
    
    if not news_data:
        print("❌ 没有找到符合条件的新闻数据")
        sys.exit(1)
    
    # 基于标题进行去重（如果未禁用）
    if not args.no_dedup:
        print("\n🔍 开始基于标题去重...")
        news_data = deduplicate_by_title(news_data)
        
        if not news_data:
            print("❌ 去重后没有剩余数据")
            sys.exit(1)
    else:
        print("\n⚠️  已禁用标题去重功能")
    
    # 生成Markdown内容
    markdown_content = format_markdown(news_data, args.hours)
    
    if args.preview:
        print("📋 预览模式 - 统计信息:")
        print(f"总条数: {len(news_data)}")
        
        # 按来源统计
        grouped_news = {}
        for row in news_data:
            source = row[2]  # source字段
            if source not in grouped_news:
                grouped_news[source] = 0
            grouped_news[source] += 1
        
        for source, count in grouped_news.items():
            print(f"  {source}: {count} 条")
        
        print(f"\n📄 Markdown内容长度: {len(markdown_content)} 字符")
        return
    
    # 保存文件
    filepath = save_markdown(markdown_content, args.hours, args.output)
    
    if filepath:
        print(f"\n🎉 导出完成!")
        print(f"📄 文件路径: {filepath}")
        print(f"📊 数据条数: {len(news_data)}")
        print(f"📏 文件大小: {os.path.getsize(filepath)} 字节")


if __name__ == "__main__":
    main()
