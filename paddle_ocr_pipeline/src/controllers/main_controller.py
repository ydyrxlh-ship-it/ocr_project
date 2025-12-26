import logging
import time
from pathlib import Path, PureWindowsPath
from datetime import datetime

class BatchOCRProcessor:
    def __init__(self, input_dir, output_base, failed_dir, ocr_service_url, llm_config):
        """
        :param input_dir: Windows路径，如 r'D:\1-文件\知识库文件'
        :param output_base: 输出根目录
        :param failed_dir: 失败文件存放目录
        :param ocr_service_url: e.g., 'http://127.0.0.1:10800/layout-parsing'
        :param llm_config: 本地LLM配置字典
        """
        # 路径处理：将Windows路径转换为WSL/Linux可访问的路径
        # 假设D盘在WSL中挂载为 /mnt/d
        self.input_dir_win = Path(input_dir)
        self.input_dir_wsl = Path('/mnt/d') / self.input_dir_win.relative_to('D:\\')
        self.output_base = Path(output_base)
        self.failed_dir = Path(failed_dir)
        self.ocr_service_url = ocr_service_url
        self.llm_config = llm_config
        
        self.setup_logging()
        self.stats = {'total': 0, 'success': 0, 'failed': 0, 'llm_corrections': 0}
        
    def setup_logging(self):
        log_file = self.output_base / f'batch_ocr_{datetime.now().strftime("%Y%m%d_%H%M%S")}.log'
        logging.basicConfig(
            level=logging.INFO,
            format='%(asctime)s - %(levelname)s - %(message)s',
            handlers=[
                logging.FileHandler(log_file, encoding='utf-8'),
                logging.StreamHandler()
            ]
        )
        self.logger = logging.getLogger(__name__)
    
    def process_all(self):
        """主处理循环"""
        self.logger.info(f"开始处理目录: {self.input_dir_win}")
        # 遍历所有支持的文件
        for file_path in self.input_dir_wsl.rglob('*'):
            if file_path.suffix.lower() in ['.pdf', '.jpg', '.jpeg', '.png']:
                self.stats['total'] += 1
                try:
                    start_time = time.time()
                    self.process_single_file(file_path)
                    elapsed = time.time() - start_time
                    self.logger.info(f"文件处理成功: {file_path.name} (用时: {elapsed:.2f}s)")
                    self.stats['success'] += 1
                except Exception as e:
                    self.logger.error(f"文件处理失败: {file_path.name}, 错误: {e}")
                    self.move_to_failed(file_path)
                    self.stats['failed'] += 1
        self.logger.info(f"处理完成。统计: {self.stats}")

    def move_to_failed(self, file_path):
        """移动失败文件到指定目录"""
        target = self.failed_dir / file_path.relative_to(self.input_dir_wsl)
        target.parent.mkdir(parents=True, exist_ok=True)
        # 这里实现复制或移动逻辑
        # shutil.copy2(file_path, target)  # 或 move
        self.logger.warning(f"已复制失败文件到: {target}")