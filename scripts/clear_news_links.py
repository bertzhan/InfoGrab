#!/usr/bin/env python3
"""
清空 news_links 表中所有记录的脚本
"""

import sys
import os

# Add project root to path
sys.path.insert(0, os.path.dirname(os.path.dirname(os.path.abspath(__file__))))

from config import DatabaseConfig

def clear_news_links_table():
    """Clear all records from news_links table"""
    try:
        # Create database connection
        db_config = DatabaseConfig()
        
        print("🔍 Checking if news_links table exists...")
        
        # Check if table exists
        conn = db_config.get_connection()
        cursor = conn.cursor()
        cursor.execute('SHOW TABLES LIKE "news_links"')
        result = cursor.fetchone()
        
        if not result:
            print("❌ news_links table does not exist")
            return False
        
        print("✅ news_links table exists")
        
        # Check current record count
        cursor.execute('SELECT COUNT(*) FROM news_links')
        count = cursor.fetchone()[0]
        print(f"📊 Current record count: {count}")
        
        if count == 0:
            print("ℹ️  No records to delete")
            return True
        
        # Confirm deletion
        print(f"\n⚠️  About to delete {count} records")
        confirm = input("Confirm deletion of all records? (type 'yes' to confirm): ")
        
        if confirm.lower() != 'yes':
            print("❌ Operation cancelled")
            return False
        
        # Delete all records
        print("🗑️  Deleting all records...")
        cursor.execute('DELETE FROM news_links')
        conn.commit()
        
        # Verify deletion result
        cursor.execute('SELECT COUNT(*) FROM news_links')
        new_count = cursor.fetchone()[0]
        
        if new_count == 0:
            print(f"✅ Successfully deleted {count} records")
            print("📊 Record count after deletion: 0")
        else:
            print(f"⚠️  Deletion may not have been completely successful, remaining records: {new_count}")
        
        cursor.close()
        conn.close()
        
        return True
        
    except Exception as e:
        print(f"❌ Error: {e}")
        return False

def main():
    """Main function"""
    print("=" * 50)
    print("🗑️  news_links table clearing tool")
    print("=" * 50)
    
    success = clear_news_links_table()
    
    if success:
        print("\n✅ Operation completed")
        sys.exit(0)
    else:
        print("\n❌ Operation failed")
        sys.exit(1)

if __name__ == "__main__":
    main()
