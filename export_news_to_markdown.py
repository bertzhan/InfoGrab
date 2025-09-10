#!/usr/bin/env python3
"""
新闻数据导出为Markdown格式脚本
从MySQL数据库中导出最近指定小时的新闻数据，保存为美观的Markdown格式
"""

import sys
import os
import argparse
from datetime import datetime, timedelta
import pymysql
from urllib.parse import urlparse
import yaml

# 添加项目根目录到Python路径
sys.path.insert(0, os.path.dirname(os.path.abspath(__file__)))

from database_config import DatabaseConfig


def load_site_config():
    """加载网站配置文件，获取网站顺序"""
    try:
        config_path = os.path.join(os.path.dirname(os.path.abspath(__file__)), 'sites_config.yaml')
        if os.path.exists(config_path):
            with open(config_path, 'r', encoding='utf-8') as f:
                config = yaml.safe_load(f)
                return config.get('sites', [])
        return []
    except Exception as e:
        print(f"⚠️ 加载网站配置失败: {e}")
        return []


def get_news_data(hours=168):
    """从数据库获取最近指定小时的新闻数据"""
    db_config = DatabaseConfig()
    
    try:
        connection = db_config.get_connection()
        cursor = connection.cursor()
        
        # 计算日期范围
        end_date = datetime.now()
        start_date = end_date - timedelta(hours=hours)
        
        # 查询SQL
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
        
        print(f"✅ 成功获取 {len(results)} 条新闻数据")
        print(f"📅 时间范围: {start_date.strftime('%Y-%m-%d %H:%M:%S')} 至 {end_date.strftime('%Y-%m-%d %H:%M:%S')}")
        
        return results
        
    except Exception as e:
        print(f"❌ 获取新闻数据失败: {e}")
        return []


def deduplicate_by_title(news_data):
    """基于标题对新闻数据进行去重"""
    if not news_data:
        return []
    
    # 用于存储已见过的标题
    seen_titles = set()
    deduplicated_data = []
    duplicate_count = 0
    
    for row in news_data:
        url, text, source, source_url, created_at, updated_at = row
        
        # 清理标题文本，用于比较
        clean_title = text.strip().lower() if text else ""
        
        # 如果标题为空或太短，跳过去重检查
        if len(clean_title) < 3:
            deduplicated_data.append(row)
            continue
        
        # 检查是否已经见过这个标题
        if clean_title in seen_titles:
            duplicate_count += 1
            print(f"🔄 发现重复标题，跳过: {text[:50]}...")
            continue
        
        # 记录这个标题
        seen_titles.add(clean_title)
        deduplicated_data.append(row)
    
    print(f"📊 去重统计: 原始 {len(news_data)} 条，去重后 {len(deduplicated_data)} 条，跳过 {duplicate_count} 条重复")
    
    return deduplicated_data


def format_markdown(news_data, hours):
    """将新闻数据格式化为美观的Markdown"""
    if not news_data:
        return "暂无数据。\n"
    
    # 按来源分组
    grouped_news = {}
    for row in news_data:
        url, text, source, source_url, created_at, updated_at = row
        if source not in grouped_news:
            grouped_news[source] = []
        grouped_news[source].append({
            'url': url,
            'text': text,
            'source_url': source_url,
            'created_at': created_at,
            'updated_at': updated_at
        })
    
    # 加载网站配置，获取网站顺序
    site_config = load_site_config()
    site_order = [site['name'] for site in site_config]
    
    # 生成Markdown内容
    # 添加一级标题，使用当日日期
    today = datetime.now().strftime('%Y-%m-%d')
    markdown_content = f"# {today} 今日关注\n\n"
    
    # 按照网站配置的顺序排列
    ordered_sources = []
    
    # 首先添加配置文件中定义的网站（按顺序）
    for site_name in site_order:
        if site_name in grouped_news:
            ordered_sources.append(site_name)
    
    # 然后添加配置文件中没有定义但数据库中有数据的网站
    for source in grouped_news.keys():
        if source not in ordered_sources:
            ordered_sources.append(source)
    
    for source in ordered_sources:
        news_list = grouped_news[source]
        # 网站名称作为二级标题
        markdown_content += f"## 📰 {source}\n\n"
        
        for i, news in enumerate(news_list, 1):
            # 清理文本，移除特殊字符
            clean_text = news['text'].replace('\n', ' ').replace('\r', ' ').strip()
            if not clean_text:
                clean_text = "无标题"
            
            # 格式化时间
            created_time = news['created_at'].strftime('%Y-%m-%d %H:%M')
            
            # 生成新闻条目
            markdown_content += f"""### {i}. {clean_text}
> **📅 时间**: {created_time}  **📄 来源**: {source} [Link]({news['url']})

"""
        
        # 添加网站间的分隔
        if len(ordered_sources) > 1:
            markdown_content += "\n\n"
    
    # 添加页脚
    markdown_content += f"""
"""
    
    return markdown_content


def save_markdown(content, hours, output_dir="./exports"):
    """保存Markdown文件"""
    # 创建输出目录
    os.makedirs(output_dir, exist_ok=True)
    
    # 生成文件名
    timestamp = datetime.now().strftime('%Y%m%d_%H%M%S')
    filename = f"news_export_{hours}hours_{timestamp}.md"
    filepath = os.path.join(output_dir, filename)
    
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
  python export_news_to_markdown.py 168        # 导出最近168小时(7天)的新闻（自动去重）
  python export_news_to_markdown.py 720        # 导出最近720小时(30天)的新闻（自动去重）
  python export_news_to_markdown.py 24 -o ./my_exports  # 导出最近24小时的新闻到指定目录
  python export_news_to_markdown.py 168 --no-dedup  # 导出最近168小时的新闻，禁用去重
  python export_news_to_markdown.py 168 --preview  # 预览模式，查看统计信息
        """
    )
    
    parser.add_argument('hours', type=int, help='导出最近多少小时的新闻数据')
    parser.add_argument('-o', '--output', default='./exports', 
                       help='输出目录 (默认: ./exports)')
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
