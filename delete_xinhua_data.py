#!/usr/bin/env python3
# -*- coding: utf-8 -*-
"""
删除news_links表中新华网的数据
"""

import sys
import os
sys.path.append(os.path.dirname(os.path.abspath(__file__)))

from database_config import DatabaseConfig
import pymysql

def delete_xinhua_data():
    """删除news_links表中新华网的数据"""
    print("🗑️ 删除news_links表中新华网的数据...")
    
    db_config = DatabaseConfig()
    
    try:
        connection = db_config.get_connection()
        cursor = connection.cursor()
        
        # 首先查询新华网的数据数量
        count_sql = "SELECT COUNT(*) FROM news_links WHERE source = '新华网'"
        cursor.execute(count_sql)
        count = cursor.fetchone()[0]
        
        if count == 0:
            print("ℹ️ news_links表中没有找到新华网的数据")
            return
        
        print(f"📊 找到 {count} 条新华网的数据")
        
        # 确认删除
        confirm = input(f"⚠️ 确定要删除这 {count} 条新华网的数据吗？(y/N): ")
        if confirm.lower() != 'y':
            print("❌ 操作已取消")
            return
        
        # 删除新华网的数据
        delete_sql = "DELETE FROM news_links WHERE source = '新华网'"
        cursor.execute(delete_sql)
        deleted_count = cursor.rowcount
        
        # 提交事务
        connection.commit()
        
        print(f"✅ 成功删除 {deleted_count} 条新华网的数据")
        
        # 验证删除结果
        cursor.execute(count_sql)
        remaining_count = cursor.fetchone()[0]
        print(f"📊 删除后剩余新华网数据: {remaining_count} 条")
        
    except Exception as e:
        print(f"❌ 删除数据失败: {e}")
        if connection:
            connection.rollback()
    finally:
        if cursor:
            cursor.close()
        if connection:
            connection.close()

def main():
    """主函数"""
    print("🚀 新华网数据删除工具")
    print("=" * 50)
    
    delete_xinhua_data()
    
    print("\n🎉 操作完成！")

if __name__ == "__main__":
    main()
