-- InfoGrab 新闻数据存储表
-- 创建数据库（如果不存在）
CREATE DATABASE IF NOT EXISTS infograb_db CHARACTER SET utf8mb4 COLLATE utf8mb4_unicode_ci;

-- 使用数据库
USE infograb_db;

-- 创建新闻链接表
CREATE TABLE IF NOT EXISTS news_links (
    url VARCHAR(2048) NOT NULL PRIMARY KEY COMMENT '新闻链接URL（主键）',
    text TEXT COMMENT '链接文本/标题',
    source VARCHAR(512) NOT NULL COMMENT '来源网站',
    source_url VARCHAR(2048) COMMENT '来源页面URL',
    created_at TIMESTAMP DEFAULT CURRENT_TIMESTAMP COMMENT '创建时间',
    updated_at TIMESTAMP DEFAULT CURRENT_TIMESTAMP ON UPDATE CURRENT_TIMESTAMP COMMENT '更新时间',
    
    -- 索引
    INDEX idx_source (source),
    INDEX idx_created_at (created_at),
    INDEX idx_source_url (source_url(255))
) ENGINE=InnoDB DEFAULT CHARSET=utf8mb4 COLLATE=utf8mb4_unicode_ci COMMENT='新闻链接存储表';

-- 创建爬取任务记录表
CREATE TABLE IF NOT EXISTS crawl_tasks (
    id INT AUTO_INCREMENT PRIMARY KEY COMMENT '主键ID',
    task_name VARCHAR(255) NOT NULL COMMENT '任务名称',
    source_url VARCHAR(2048) NOT NULL COMMENT '爬取源URL',
    crawl_mode ENUM('static', 'js', 'smart') NOT NULL COMMENT '爬取模式',
    status ENUM('running', 'completed', 'failed') DEFAULT 'running' COMMENT '任务状态',
    links_count INT DEFAULT 0 COMMENT '提取的链接数量',
    start_time TIMESTAMP DEFAULT CURRENT_TIMESTAMP COMMENT '开始时间',
    end_time TIMESTAMP NULL COMMENT '结束时间',
    error_message TEXT COMMENT '错误信息',
    
    -- 索引
    INDEX idx_task_name (task_name),
    INDEX idx_status (status),
    INDEX idx_start_time (start_time)
) ENGINE=InnoDB DEFAULT CHARSET=utf8mb4 COLLATE=utf8mb4_unicode_ci COMMENT='爬取任务记录表';

-- 插入示例数据（可选）
-- INSERT INTO news_links (url, text, source, source_url) VALUES 
-- ('https://example.com/news1', '示例新闻标题1', '示例网站', 'https://example.com'),
-- ('https://example.com/news2', '示例新闻标题2', '示例网站', 'https://example.com');
