# paddle_ocr_pipeline/__init__.py
"""
PaddleOCR-VL 本地部署与批量处理系统
"""

__version__ = "1.0.0"
__author__ = "OCR Processing Team"

# 添加必要的导入
import sys
from pathlib import Path

# 添加项目根目录到Python路径
project_root = Path(__file__).parent
sys.path.insert(0, str(project_root))

# 导出主要类
from src.controllers.complete_processor import CompletePDFProcessor
from src.controllers.parallel_processor import ParallelPDFProcessor
from src.controllers.batch_processor import BatchPDFProcessor
from src.utils.monitor import SystemMonitor

__all__ = [
    'CompletePDFProcessor',
    'ParallelPDFProcessor',
    'BatchPDFProcessor',
    'SystemMonitor'
]