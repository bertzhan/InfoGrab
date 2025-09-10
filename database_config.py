#!/usr/bin/env python3
"""
数据库配置文件
包含MySQL数据库连接配置和测试功能
"""

import pymysql
from datetime import datetime
import os


class DatabaseConfig:
    """数据库配置类"""
    
    def __init__(self):
        # 从环境变量或默认值获取配置
        self.host = os.getenv('MYSQL_HOST', 'localhost')
        self.port = int(os.getenv('MYSQL_PORT', 3306))
        self.user = os.getenv('MYSQL_USER', 'root')
        self.password = os.getenv('MYSQL_PASSWORD', '')
        self.database = os.getenv('MYSQL_DATABASE', 'infograb_db')
        self.charset = 'utf8mb4'
    
    def get_connection(self):
        """获取数据库连接"""
        try:
            connection = pymysql.connect(
                host=self.host,
                port=self.port,
                user=self.user,
                password=self.password,
                database=self.database,
                charset=self.charset,
                autocommit=False
            )
            return connection
        except Exception as e:
            raise Exception(f"数据库连接失败: {e}")
    
    def test_connection(self):
        """测试数据库连接"""
        try:
            connection = self.get_connection()
            cursor = connection.cursor()
            cursor.execute("SELECT VERSION()")
            version = cursor.fetchone()
            cursor.close()
            connection.close()
            print(f"✅ 数据库连接成功! MySQL版本: {version[0]}")
            return True
        except Exception as e:
            print(f"❌ 数据库连接失败: {e}")
            return False
    
    def create_tables(self):
        """创建数据库表"""
        try:
            connection = self.get_connection()
            cursor = connection.cursor()
            
            # 读取SQL文件并执行
            sql_file = os.path.join(os.path.dirname(__file__), 'database_setup.sql')
            if os.path.exists(sql_file):
                with open(sql_file, 'r', encoding='utf-8') as f:
                    sql_content = f.read()
                
                # 分割SQL语句并执行
                sql_statements = [stmt.strip() for stmt in sql_content.split(';') if stmt.strip()]
                
                for sql in sql_statements:
                    if sql:
                        cursor.execute(sql)
                
                connection.commit()
                print("✅ 数据库表创建成功!")
            else:
                print("❌ 找不到database_setup.sql文件")
                return False
                
        except Exception as e:
            print(f"❌ 创建数据库表失败: {e}")
            return False
        finally:
            if 'cursor' in locals():
                cursor.close()
            if 'connection' in locals():
                connection.close()
    
    def get_stats(self):
        """获取数据库统计信息"""
        try:
            connection = self.get_connection()
            cursor = connection.cursor()
            
            # 获取新闻链接数量
            cursor.execute("SELECT COUNT(*) FROM news_links")
            links_count = cursor.fetchone()[0]
            
            # 获取爬取任务数量
            cursor.execute("SELECT COUNT(*) FROM crawl_tasks")
            tasks_count = cursor.fetchone()[0]
            
            # 获取最近的任务
            cursor.execute("""
                SELECT task_name, source_url, status, links_count, start_time, end_time
                FROM crawl_tasks 
                ORDER BY start_time DESC 
                LIMIT 5
            """)
            recent_tasks = cursor.fetchall()
            
            cursor.close()
            connection.close()
            
            print(f"📊 数据库统计信息:")
            print(f"  - 新闻链接总数: {links_count}")
            print(f"  - 爬取任务总数: {tasks_count}")
            print(f"  - 最近5个任务:")
            for task in recent_tasks:
                print(f"    * {task[0]} - {task[2]} - {task[3]}条链接 - {task[4]}")
            
            return {
                'links_count': links_count,
                'tasks_count': tasks_count,
                'recent_tasks': recent_tasks
            }
            
        except Exception as e:
            print(f"❌ 获取统计信息失败: {e}")
            return None


def main():
    """主函数 - 用于测试和初始化数据库"""
    print("🗄️ InfoGrab 数据库配置工具")
    print("=" * 50)
    
    db_config = DatabaseConfig()
    
    # 测试连接
    if not db_config.test_connection():
        print("\n请检查数据库配置:")
        print(f"  - 主机: {db_config.host}")
        print(f"  - 端口: {db_config.port}")
        print(f"  - 用户: {db_config.user}")
        print(f"  - 数据库: {db_config.database}")
        print("\n可以通过环境变量设置:")
        print("  export MYSQL_HOST=localhost")
        print("  export MYSQL_PORT=3306")
        print("  export MYSQL_USER=root")
        print("  export MYSQL_PASSWORD=your_password")
        print("  export MYSQL_DATABASE=infograb_db")
        return
    
    # 创建表
    print("\n📋 创建数据库表...")
    db_config.create_tables()
    
    # 显示统计信息
    print("\n📊 数据库统计信息:")
    db_config.get_stats()


if __name__ == '__main__':
    main()

