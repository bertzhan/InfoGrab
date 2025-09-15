#!/bin/bash
source /root/miniconda/etc/profile.d/conda.sh
conda activate grab
cd /root/InfoGrab
python scripts/export_news_to_markdown.py 24 -s "36氪,华尔街日报,FT中文网,哈佛商业评论,财新网,Daily Paper"
cd InfoLog
python sync_summary.py
python git_submit.py
