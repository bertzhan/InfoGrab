#!/bin/bash
source /root/miniconda/etc/profile.d/conda.sh
conda activate grab
cd /root/InfoGrab
python scripts/batch_crawler.py sites_config.yaml
