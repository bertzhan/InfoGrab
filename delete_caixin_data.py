#!/usr/bin/env python3
# -*- coding: utf-8 -*-
"""
删除财新网的数据
"""

import sys
import os
sys.path.append(os.path.dirname(os.path.abspath(__file__)))

from database_config import DatabaseConfig
import pymysql

def delete_caixin_data():
    """删除财新网的数据"""
    print("🔍 检查财新网数据情况...")
    
    db_config = DatabaseConfig()
    
    try:
        connection = db_config.get_connection()
        cursor = connection.cursor()
        
        # 查询财新网的数据量
        count_sql = "SELECT COUNT(*) FROM news_links WHERE source = '财新网'"
        cursor.execute(count_sql)
        count = cursor.fetchone()[0]
        
        print(f"📊 财新网数据量: {count} 条")
        
        if count == 0:
            print("ℹ️ 没有找到财新网的数据")
            return
        
        # 显示一些示例数据
        sample_sql = """
        SELECT url, text, created_at 
        FROM news_links 
        WHERE source = '财新网' 
        ORDER BY created_at DESC 
        LIMIT 5
        """
        cursor.execute(sample_sql)
        samples = cursor.fetchall()
        
        print("\n📋 财新网数据示例:")
        for i, (url, text, created_at) in enumerate(samples, 1):
            print(f"{i}. 标题: '{text}'")
            print(f"   URL: {url}")
            print(f"   时间: {created_at}")
            print()
        
        # 确认删除
        confirm = input(f"⚠️ 确定要删除 {count} 条财新网数据吗？(y/N): ").strip().lower()
        
        if confirm == 'y':
            # 删除财新网数据
            delete_sql = "DELETE FROM news_links WHERE source = '财新网'"
            cursor.execute(delete_sql)
            deleted_count = cursor.rowcount
            
            connection.commit()
            
            print(f"✅ 已删除 {deleted_count} 条财新网数据")
        else:
            print("❌ 取消删除操作")
            
    except Exception as e:
        print(f"❌ 操作失败: {e}")
        if 'connection' in locals():
            connection.rollback()
    finally:
        if 'connection' in locals():
            connection.close()

if __name__ == "__main__":
    delete_caixin_data()
