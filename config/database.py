"""
Database configuration and connection management.
"""

import pymysql
from typing import Optional, Dict, Any, List, Tuple
from datetime import datetime, timedelta
from pathlib import Path

from .settings import settings


class DatabaseConfig:
    """Database configuration and connection management."""
    
    def __init__(self):
        self.config = settings.get_database_config()
        self.connection: Optional[pymysql.Connection] = None
        self.cursor: Optional[pymysql.cursors.Cursor] = None
    
    def get_connection(self) -> pymysql.Connection:
        """Get database connection."""
        try:
            connection = pymysql.connect(
                host=self.config['host'],
                port=self.config['port'],
                user=self.config['user'],
                password=self.config['password'],
                database=self.config['database'],
                charset=self.config['charset'],
                autocommit=False
            )
            return connection
        except Exception as e:
            raise Exception(f"数据库连接失败: {e}")
    
    def test_connection(self) -> bool:
        """Test database connection."""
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
    
    def create_tables(self) -> bool:
        """Create database tables."""
        try:
            connection = self.get_connection()
            cursor = connection.cursor()
            
            # Read SQL file and execute
            sql_file = settings.DATABASE_SETUP_PATH
            if sql_file.exists():
                with open(sql_file, 'r', encoding='utf-8') as f:
                    sql_content = f.read()
                
                # Split SQL statements and execute
                sql_statements = [stmt.strip() for stmt in sql_content.split(';') if stmt.strip()]
                
                for sql in sql_statements:
                    if sql:
                        cursor.execute(sql)
                
                connection.commit()
                print("✅ 数据库表创建成功!")
                return True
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
    
    def get_stats(self) -> Optional[Dict[str, Any]]:
        """Get database statistics."""
        try:
            connection = self.get_connection()
            cursor = connection.cursor()
            
            # Get news links count
            cursor.execute("SELECT COUNT(*) FROM news_links")
            links_count = cursor.fetchone()[0]
            
            # Get crawl tasks count
            cursor.execute("SELECT COUNT(*) FROM crawl_tasks")
            tasks_count = cursor.fetchone()[0]
            
            # Get recent tasks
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
    
    def insert_news_link(self, url: str, text: str, source: str, source_url: str) -> bool:
        """Insert a news link into the database."""
        try:
            connection = self.get_connection()
            cursor = connection.cursor()
            
            sql = """
            INSERT INTO news_links (url, text, source, source_url, created_at)
            VALUES (%s, %s, %s, %s, %s)
            ON DUPLICATE KEY UPDATE
                text = VALUES(text),
                source = VALUES(source),
                source_url = VALUES(source_url),
                updated_at = CURRENT_TIMESTAMP
            """
            
            cursor.execute(sql, (url, text, source, source_url, datetime.now()))
            connection.commit()
            
            cursor.close()
            connection.close()
            return True
            
        except Exception as e:
            print(f"❌ 插入新闻链接失败: {e}")
            return False
    
    def record_crawl_task_start(self, task_name: str, source_url: str, crawl_mode: str) -> bool:
        """Record crawl task start."""
        try:
            connection = self.get_connection()
            cursor = connection.cursor()
            
            sql = """
            INSERT INTO crawl_tasks (task_name, source_url, crawl_mode, status, start_time)
            VALUES (%s, %s, %s, %s, %s)
            """
            
            cursor.execute(sql, (task_name, source_url, crawl_mode, 'running', datetime.now()))
            connection.commit()
            
            cursor.close()
            connection.close()
            return True
            
        except Exception as e:
            print(f"❌ 记录爬取任务开始失败: {e}")
            return False
    
    def record_crawl_task_end(self, task_name: str, links_count: int, status: str = 'completed') -> bool:
        """Record crawl task end."""
        try:
            connection = self.get_connection()
            cursor = connection.cursor()
            
            sql = """
            UPDATE crawl_tasks 
            SET status = %s, links_count = %s, end_time = %s
            WHERE task_name = %s AND status = 'running'
            ORDER BY start_time DESC LIMIT 1
            """
            
            cursor.execute(sql, (status, links_count, datetime.now(), task_name))
            connection.commit()
            
            cursor.close()
            connection.close()
            return True
            
        except Exception as e:
            print(f"❌ 记录爬取任务结束失败: {e}")
            return False
    
    def get_news_data(self, hours: int = 168) -> List[Tuple]:
        """Get news data from the last specified hours."""
        try:
            connection = self.get_connection()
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
            
            return results
            
        except Exception as e:
            print(f"❌ 获取新闻数据失败: {e}")
            return []
    
    def clear_news_links(self) -> bool:
        """Clear all news links."""
        try:
            connection = self.get_connection()
            cursor = connection.cursor()
            
            cursor.execute('DELETE FROM news_links')
            deleted_count = cursor.rowcount
            connection.commit()
            
            cursor.close()
            connection.close()
            
            print(f"✅ 成功删除 {deleted_count} 条记录")
            return True
            
        except Exception as e:
            print(f"❌ 清空新闻链接失败: {e}")
            return False
    
    def delete_by_source(self, source: str) -> bool:
        """Delete news links by source."""
        try:
            connection = self.get_connection()
            cursor = connection.cursor()
            
            cursor.execute('DELETE FROM news_links WHERE source = %s', (source,))
            deleted_count = cursor.rowcount
            connection.commit()
            
            cursor.close()
            connection.close()
            
            print(f"✅ 成功删除 {deleted_count} 条 {source} 的记录")
            return True
            
        except Exception as e:
            print(f"❌ 删除 {source} 数据失败: {e}")
            return False
