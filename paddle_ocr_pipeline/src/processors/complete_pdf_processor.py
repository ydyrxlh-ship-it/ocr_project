import json
import time
import re
from pathlib import Path
from typing import Dict, List, Any
import logging

# 导入你已经验证好的组件
from paddle_ocr_pipeline.src.processors.pdf_processor import PDFProcessor
from paddle_ocr_pipeline.src.processors.ocr_client import OCRServiceClient
from paddle_ocr_pipeline.src.processors.formula_processor import FormulaProcessor
from paddle_ocr_pipeline.src.processors.table_processor import TableProcessor
from paddle_ocr_pipeline.src.processors.llm_client import OllamaClient
from paddle_ocr_pipeline.src.utils.logger import setup_logger

class CompletePDFProcessor:
    """完整的PDF处理管线：拆分 -> OCR -> 公式/表格修正 -> 合并输出"""
    
    def __init__(self, ocr_service_url: str, llm_base_url: str):
        self.logger = setup_logger("complete_processor")
        self.ocr_client = OCRServiceClient(ocr_service_url)
        self.llm_client = OllamaClient(llm_base_url)
        
        # 初始化子处理器
        self.pdf_processor = PDFProcessor()
        self.formula_processor = FormulaProcessor(self.llm_client)
        self.table_processor = TableProcessor(self.llm_client)
        
    def _prepare_output_dirs(self, output_dir: Path) -> Dict[str, Path]:
        """创建结构化的输出目录"""
        dirs = {
            'base': output_dir,
            'images': output_dir / "images",       # 提取的图片
            'pages': output_dir / "pages",         # 每一页的Markdown
            'debug': output_dir / "debug_json",    # 原始OCR响应
            'temp': output_dir / "temp_split"      # PDF拆分后的图片
        }
        for d in dirs.values():
            d.mkdir(parents=True, exist_ok=True)
        return dirs

    def process_pdf_complete(self, pdf_path: Path, output_dir: Path, llm_model: str) -> Dict[str, Any]:
        """处理整个PDF的完整流程"""
        start_time = time.time()
        pdf_path = Path(pdf_path)
        self.logger.info(f"开始处理文档: {pdf_path.name}")
        
        # 1. 准备目录
        dirs = self._prepare_output_dirs(output_dir)
        
        # 2. PDF转图片
        page_images = self.pdf_processor.pdf_to_images(str(pdf_path), str(dirs['temp']))
        self.logger.info(f"PDF已拆分为 {len(page_images)} 页图片")
        
        all_results = []
        all_text_segments = []

        # 3. 逐页处理
        for i, img_path in enumerate(page_images):
            page_num = i + 1
            self.logger.info(f"--- 正在处理第 {page_num}/{len(page_images)} 页 ---")
            
            try:
                # A. 调用OCR
                ocr_resp = self.ocr_client.ocr_image(Path(img_path))
                
                # 保存Debug信息
                with open(dirs['debug'] / f"page_{page_num}.json", 'w', encoding='utf-8') as f:
                    json.dump(ocr_resp, f, ensure_ascii=False, indent=2)
                
                # B. 提取内容（假设PaddleOCR-VL返回的是layoutParsingResults）
                raw_markdown = ""
                if 'result' in ocr_resp and 'layoutParsingResults' in ocr_resp['result']:
                    # 拼接所有版面块的文本
                    blocks = ocr_resp['result']['layoutParsingResults']
                    raw_markdown = "\n\n".join([b.get('markdown', {}).get('text', '') for b in blocks])
                
                # C. 公式修正
                corrected_text, f_logs = self.formula_processor.process_markdown_formulas(raw_markdown, page_num)
                
                # D. 表格修正
                final_text, t_logs = self.table_processor.process_markdown_tables(corrected_text, page_num)
                
                # E. 保存单页结果
                page_md_path = dirs['pages'] / f"page_{page_num:03d}.md"
                with open(page_md_path, 'w', encoding='utf-8') as f:
                    f.write(final_text)
                
                all_text_segments.append(final_text)
                all_results.append({
                    "page": page_num,
                    "formula_corrections": len(f_logs),
                    "table_corrections": len(t_logs)
                })
                
            except Exception as e:
                self.logger.error(f"第 {page_num} 页处理失败: {e}")

        # 4. 合并最终结果
        final_md_content = f"# 文档解析报告: {pdf_path.name}\n\n"
        final_md_content += "\n\n---\n\n".join(all_text_segments)
        
        final_md_path = dirs['base'] / f"{pdf_path.stem}_final.md"
        with open(final_md_path, 'w', encoding='utf-8') as f:
            f.write(final_md_content)
            
        processing_time = time.time() - start_time
        self.logger.info(f"✅ 文档处理完成！耗时: {processing_time:.2f}s")
        
        return {
            "total_pages": len(page_images),
            "output_file": str(final_md_path),
            "processing_time_seconds": processing_time
        }