# 新闻数据导出工具使用指南

## 📋 概述

`export_news_to_markdown.py` 是一个用于从MySQL数据库中导出新闻数据为Markdown格式的脚本。它可以将最近指定天数的新闻数据整理成结构化的Markdown文档，便于阅读和分享。

## 🚀 功能特性

- ✅ 从MySQL数据库导出新闻数据
- ✅ 支持指定天数范围
- ✅ 按来源网站分组显示
- ✅ 生成结构化的Markdown文档
- ✅ 包含统计信息和元数据
- ✅ 支持预览模式
- ✅ 自定义输出目录

## 📦 依赖要求

- Python 3.6+
- PyMySQL
- 已配置的MySQL数据库连接

## 🔧 使用方法

### 基本用法

```bash
# 导出最近7天的新闻
python export_news_to_markdown.py 7

# 导出最近30天的新闻
python export_news_to_markdown.py 30

# 导出最近1天的新闻
python export_news_to_markdown.py 1
```

### 高级用法

```bash
# 指定输出目录
python export_news_to_markdown.py 7 -o ./my_exports

# 预览模式（只显示统计信息，不生成文件）
python export_news_to_markdown.py 7 --preview

# 查看帮助信息
python export_news_to_markdown.py --help
```

## 📊 输出格式

生成的Markdown文件包含以下部分：

### 1. 导出信息
- 导出时间
- 数据范围（天数）
- 总条数
- 数据来源

### 2. 新闻列表
按来源网站分组，每个新闻包含：
- 标题/文本
- 链接URL
- 创建时间
- 来源页面URL

### 3. 统计信息
- 各来源网站的新闻数量
- 占比统计表格

### 4. 说明信息
- 数据来源说明
- 排序方式
- 导出时间

## 📁 文件命名规则

生成的文件按以下格式命名：
```
news_export_{days}days_{timestamp}.md
```

例如：
- `news_export_7days_20250910_144200.md`
- `news_export_30days_20250910_150000.md`

## 📈 示例输出

### 预览模式输出
```
🚀 新闻数据导出工具
==================================================
📅 导出范围: 最近 7 天
📁 输出目录: ./exports

✅ 成功获取 1617 条新闻数据
📅 时间范围: 2025-09-03 14:42:00 至 2025-09-10 14:42:00
📋 预览模式 - 统计信息:
总条数: 1617
  people.com.cn: 530 条
  news.cn: 649 条
  zaobao.com.sg: 149 条
  36kr.com: 219 条
  news.sina.com.cn: 51 条

📄 Markdown内容长度: 363722 字符
```

### 完整导出输出
```
🚀 新闻数据导出工具
==================================================
📅 导出范围: 最近 7 天
📁 输出目录: ./exports

✅ 成功获取 1617 条新闻数据
📅 时间范围: 2025-09-03 14:42:00 至 2025-09-10 14:42:00
✅ Markdown文件已保存: ./exports/news_export_7days_20250910_144200.md

🎉 导出完成!
📄 文件路径: ./exports/news_export_7days_20250910_144200.md
📊 数据条数: 1617
📏 文件大小: 430714 字节
```

## 📝 Markdown文件示例

```markdown
# 新闻数据导出

## 📊 导出信息

- **导出时间**: 2025-09-10 14:42:00
- **数据范围**: 最近 7 天
- **总条数**: 1617 条
- **数据来源**: MySQL数据库 (infograb_db.news_links)

---

## 📰 新闻列表

### 📰 people.com.cn (530 条)

1. **人民网藏文版**
   - 🔗 链接: [http://xizang.people.com.cn/](http://xizang.people.com.cn/)
   - 📅 时间: 2025-09-10 14:20:40
   - 📄 来源: [http://www.people.com.cn](http://www.people.com.cn)

2. **Aen Banjsawcuengh Yinzminzvangj--人民网壮语**
   - 🔗 链接: [http://sawcuengh.people.com.cn/](http://sawcuengh.people.com.cn/)
   - 📅 时间: 2025-09-10 14:20:39
   - 📄 来源: [http://www.people.com.cn](http://www.people.com.cn)

---

## 📈 统计信息

| 来源网站 | 新闻数量 | 占比 |
|---------|---------|------|
| people.com.cn | 530 | 32.8% |
| news.cn | 649 | 40.1% |
| zaobao.com.sg | 149 | 9.2% |
| 36kr.com | 219 | 13.5% |
| news.sina.com.cn | 51 | 3.2% |

| **总计** | **1617** | **100.0%** |
```

## ⚙️ 配置说明

脚本使用项目中的 `database_config.py` 来连接MySQL数据库，确保：

1. MySQL服务正在运行
2. 数据库连接配置正确
3. `news_links` 表存在且有数据

## 🔍 故障排除

### 常见问题

1. **数据库连接失败**
   ```
   ❌ 获取新闻数据失败: (2003, "Can't connect to MySQL server")
   ```
   - 检查MySQL服务是否运行
   - 验证数据库连接配置

2. **没有数据**
   ```
   ❌ 没有找到符合条件的新闻数据
   ```
   - 检查数据库中是否有数据
   - 调整天数参数

3. **权限问题**
   ```
   ❌ 保存文件失败: Permission denied
   ```
   - 检查输出目录的写入权限
   - 使用不同的输出目录

## 📚 相关文件

- `export_news_to_markdown.py` - 主脚本文件
- `database_config.py` - 数据库配置
- `sites_config.yaml` - 网站配置文件
- `MYSQL_SETUP_GUIDE.md` - MySQL设置指南

## 🎯 使用场景

- 📊 生成新闻数据报告
- 📰 创建新闻摘要文档
- 🔍 数据分析和统计
- 📝 内容整理和归档
- 🤝 数据分享和展示


