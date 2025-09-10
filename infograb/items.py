# Define here the models for your scraped items
#
# See documentation in:
# https://docs.scrapy.org/en/latest/topics/items.html

import scrapy


class LinkItem(scrapy.Item):
    # define the fields for your item here like:
    url = scrapy.Field()  # href链接
    text = scrapy.Field()  # 链接文本
    source_url = scrapy.Field()  # 来源页面URL

