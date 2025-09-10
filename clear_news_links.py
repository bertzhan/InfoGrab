#!/usr/bin/env python3
"""
清空 news_links 表中所有记录的脚本
"""

import sys
import os
from database_config import DatabaseConfig

def clear_news_links_table():
    """清空 news_links 表中的所有记录"""
    try:
        # 创建数据库连接
        db_config = DatabaseConfig()
        conn = db_config.get_connection()
        cursor = conn.cursor()
        
        print("🔍 检查 news_links 表是否存在...")
        
        # 检查表是否存在
        cursor.execute('SHOW TABLES LIKE "news_links"')
        result = cursor.fetchone()
        
        if not result:
            print("❌ news_links 表不存在")
            return False
        
        print("✅ news_links 表存在")
        
        # 查看当前记录数
        cursor.execute('SELECT COUNT(*) FROM news_links')
        count = cursor.fetchone()[0]
        print(f"📊 当前记录数: {count}")
        
        if count == 0:
            print("ℹ️  表中没有记录需要删除")
            return True
        
        # 确认删除操作
        print(f"\n⚠️  即将删除 {count} 条记录")
        confirm = input("确认删除所有记录吗？(输入 'yes' 确认): ")
        
        if confirm.lower() != 'yes':
            print("❌ 操作已取消")
            return False
        
        # 删除所有记录
        print("🗑️  正在删除所有记录...")
        cursor.execute('DELETE FROM news_links')
        conn.commit()
        
        # 验证删除结果
        cursor.execute('SELECT COUNT(*) FROM news_links')
        new_count = cursor.fetchone()[0]
        
        if new_count == 0:
            print(f"✅ 成功删除 {count} 条记录")
            print("📊 删除后记录数: 0")
        else:
            print(f"⚠️  删除操作可能未完全成功，剩余记录数: {new_count}")
        
        cursor.close()
        conn.close()
        
        return True
        
    except Exception as e:
        print(f"❌ 错误: {e}")
        return False

def main():
    """主函数"""
    print("=" * 50)
    print("🗑️  news_links 表清空工具")
    print("=" * 50)
    
    success = clear_news_links_table()
    
    if success:
        print("\n✅ 操作完成")
        sys.exit(0)
    else:
        print("\n❌ 操作失败")
        sys.exit(1)

if __name__ == "__main__":
    main()
