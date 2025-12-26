import os
import time
from pathlib import Path
from typing import List, Dict
from src.controllers.complete_processor import CompletePDFProcessor
from src.utils.logger import setup_logger

class BatchProcessor:
    """批量处理文件夹中的PDF文件"""
    
    def __init__(self, ocr_service_url: str, llm_base_url: str):
        self.logger = setup_logger("batch_processor")
        self.processor = CompletePDFProcessor(ocr_service_url, llm_base_url)
        
    def process_directory(self, input_dir: str, output_root: str, model_name: str):
        input_path = Path(input_dir)
        output_path = Path(output_root)
        
        # 1. 获取所有PDF文件
        pdf_files = list(input_path.glob("*.pdf"))
        self.logger.info(f"🚀 开始批量任务：在 {input_dir} 发现 {len(pdf_files)} 个PDF文件")
        
        summary_results = []
        start_time = time.time()

        # 2. 循环处理
        for i, pdf_file in enumerate(pdf_files):
            self.logger.info(f"\n{'='*20} 正在处理 ({i+1}/{len(pdf_files)}): {pdf_file.name} {'='*20}")
            
            # 为每个PDF创建一个独立的输出子目录
            pdf_output_dir = output_path / pdf_file.stem
            
            try:
                result = self.processor.process_pdf_complete(
                    pdf_path=pdf_file,
                    output_dir=pdf_output_dir,
                    llm_model=model_name
                )
                summary_results.append({
                    "file": pdf_file.name,
                    "status": "Success",
                    "pages": result.get("total_pages", 0),
                    "time": result.get("processing_time_seconds", 0)
                })
            except Exception as e:
                self.logger.error(f"❌ 处理文件 {pdf_file.name} 时崩溃: {e}")
                summary_results.append({
                    "file": pdf_file.name,
                    "status": "Failed",
                    "error": str(e)
                })

        # 3. 打印总结报告
        total_time = time.time() - start_time
        self.logger.info(f"\n{'#'*30}\n批量任务完成！总耗时: {total_time:.2f}秒")
        for res in summary_results:
            status_icon = "✅" if res["status"] == "Success" else "❌"
            self.logger.info(f"{status_icon} {res['file']}: {res['status']} ({res.get('pages', 0)}页)")