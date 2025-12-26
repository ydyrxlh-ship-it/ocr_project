import json
import time
import re
import base64
from pathlib import Path
from typing import Dict, List, Any
import concurrent.futures # 导入并发库

from paddle_ocr_pipeline.src.processors.pdf_processor import PDFProcessor
from paddle_ocr_pipeline.src.processors.ocr_client import OCRServiceClient
from paddle_ocr_pipeline.src.processors.formula_processor import FormulaProcessor
from paddle_ocr_pipeline.src.processors.table_processor import TableProcessor
from paddle_ocr_pipeline.src.processors.llm_client import OllamaClient
from paddle_ocr_pipeline.src.utils.logger import setup_logger
from paddle_ocr_pipeline.src.processors.output_formatter import OutputFormatter

class CompletePDFProcessor:
    def __init__(self, ocr_service_url: str, llm_base_url: str):
        self.logger = setup_logger("complete_processor")
        self.ocr_client = OCRServiceClient(ocr_service_url)
        self.llm_client = OllamaClient(llm_base_url)
        self.pdf_processor = PDFProcessor()
        self.formula_processor = FormulaProcessor(self.llm_client)
        self.table_processor = TableProcessor(self.llm_client)
        self.formatter = OutputFormatter()

    def _get_paths(self, output_root: Path, file_stem: str) -> Dict[str, Path]:
        """统一定义所有路径"""
        base = output_root / file_stem
        return {
            'base': base,
            'assets_img': base / "assets" / "images",
            'assets_tab': base / "assets" / "tables",
            'assets_for': base / "assets" / "formulas",
            'debug_lay': base / "debug" / "layout",
            'debug_ocr': base / "debug" / "ocr_raw",
            'reports': base / "reports",
            'temp': base / "temp_split"
        }

    def process_pdf_complete(self, pdf_path: Path, output_root: Path, llm_model: str):
        start_time = time.time()
        file_stem = pdf_path.stem
        paths = self._get_paths(output_root, file_stem)
        
        # 1. 初始化目录
        for p in paths.values(): p.mkdir(parents=True, exist_ok=True)

        # 2. PDF转图片
        page_images = self.pdf_processor.pdf_to_images(str(pdf_path), str(paths['temp']))
        self.logger.info(f"🚀 文档拆分完成，共 {len(page_images)} 页。开始并行处理...")

        # 3. 并行处理逻辑
        results_map = {} # 用于存储乱序完成的结果
        
        # 使用线程池 (由于主要是API请求，线程池比进程池更轻量且有效)
        # 4060Ti 16GB 建议开启 2-3 个并发
        with concurrent.futures.ThreadPoolExecutor(max_workers=2) as executor:
            # 提交任务
            future_to_page = {
                executor.submit(
                    self._process_single_page_task, 
                    Path(img_path), i+1, paths, file_stem, llm_model
                ): i+1 for i, img_path in enumerate(page_images)
            }
            
            # 等待任务完成
            for future in concurrent.futures.as_completed(future_to_page):
                page_num = future_to_page[future]
                try:
                    page_data = future.result()
                    results_map[page_num] = page_data
                except Exception as e:
                    self.logger.error(f"❌ 第 {page_num} 页执行崩溃: {e}")

        # 4. 结果重排与合并 (并发完成后必须按页码排序)
        all_pages_text = []
        all_val_logs = []
        perf_stats = []
        
        for p_num in sorted(results_map.keys()):
            res = results_map[p_num]
            all_pages_text.append(res['content'])
            all_val_logs.extend(res['val_logs'])
            perf_stats.append(res['stats'])

        # 5. 生成最终主成果物
        full_md = "\n\n".join(all_pages_text)
        self.formatter.save_to_multiple_formats(
            full_md, paths['base'] / file_stem, 
            metadata={"source": pdf_path.name, "pages": len(page_images)}
        )

        # 6. 生成报表
        self._save_reports(paths, file_stem, pdf_path.name, perf_stats, all_val_logs)

        total_dur = time.time() - start_time
        self.logger.info(f"✨ 全文档并行处理完成！总耗时: {total_dur:.1f}s")
        return {"output_dir": str(paths['base'])}

    def _process_single_page_task(self, img_path: Path, p_num: int, paths: Dict, file_stem: str, llm_model: str) -> Dict:
        """单页处理的核心任务单元 (支持断点续传检测)"""
        
        # --- 断点续传检查 ---
        # 如果原始OCR JSON已存在，我们认为这一页已经处理过（可以更严谨点检查MD是否存在）
        ocr_json_path = paths['debug_ocr'] / f"{file_stem}_page_{p_num:03d}.json"
        
        # 如果你希望支持极速续传，可以取消下面代码的注释：
        # if ocr_json_path.exists():
        #     self.logger.info(f"⏭️  [Page {p_num:03d}] 检测到缓存，跳过。")
        #     return {"content": "缓存内容(需读取)...", "val_logs": [], "stats": {}}

        p_start = time.time()
        
        # 1. OCR 阶段
        ocr_start = time.time()
        ocr_res = self.ocr_client.ocr_image(img_path)
        ocr_time = time.time() - ocr_start
        
        res_data = ocr_res.get('result', {})
        blocks = res_data.get('layoutParsingResults') or res_data.get('layout_parsing_result') or []
        
        # 保存 Debug
        ocr_json_path.write_text(json.dumps(ocr_res, ensure_ascii=False), encoding='utf-8')
        if res_data.get('image'):
            (paths['debug_lay'] / f"{file_stem}_page_{p_num:03d}.png").write_bytes(base64.b64decode(res_data['image']))

        # 2. 解析与修正
        llm_start = time.time()
        content_list = []
        val_logs = []
        f_cnt, t_cnt = 0, 0

        for idx, block in enumerate(blocks):
            b_type = block.get('type', 'text')
            b_text = block.get('markdown', {}).get('text', '')

            # 资产提取：图片
            if b_type == 'image' or 'image' in block.get('res', {}):
                img_data = block.get('res', {}).get('image')
                if img_data:
                    img_name = f"{file_stem}_page_{p_num:03d}_{idx:02d}.png"
                    (paths['assets_img'] / img_name).write_bytes(base64.b64decode(img_data))
                    b_text = f"![图片](assets/images/{img_name})\n"

            # 资产提取与LLM修正：公式/表格
            if re.search(r'\$|\\|<table', b_text):
                # 公式
                b_text, f_results = self.formula_processor.process_markdown_formulas(b_text, p_num)
                for f_idx, fl in enumerate(f_results):
                    f_name = f"{file_stem}_page_{p_num:03d}_{f_idx:02d}.tex"
                    (paths['assets_for'] / f_name).write_text(fl.get('corrected', ''), encoding='utf-8')
                
                # 表格
                b_text, t_results = self.table_processor.process_markdown_tables(b_text, p_num)
                for t_idx, tl in enumerate(t_results):
                    t_name = f"{file_stem}_page_{p_num:03d}_{t_idx:02d}.html"
                    (paths['assets_tab'] / t_name).write_text(tl.get('corrected', ''), encoding='utf-8')

                f_cnt += len(f_results)
                t_cnt += len(t_results)
                val_logs.extend(f_results + t_results)

            content_list.append(b_text)

        llm_time = time.time() - llm_start
        p_total = time.time() - p_start
        
        self.logger.info(f"✅ Page {p_num:03d} | OCR: {ocr_time:.1f}s | LLM: {llm_time:.1f}s | 修正: {f_cnt+t_cnt}")

        return {
            "content": "\n".join(content_list),
            "val_logs": val_logs,
            "stats": {
                "page": p_num, "ocr": ocr_time, "llm": llm_time, 
                "total": p_total, "f": f_cnt, "t": t_cnt
            }
        }

    def _save_reports(self, paths, file_stem, doc_name, perf_stats, val_logs):
        """生成最终报表"""
        log_md = f"# 处理性能日志: {doc_name}\n\n"
        log_md += "| 页码 | OCR耗时 | LLM耗时 | 总耗时 | 公式 | 表格 |\n|:---|:---|:---|:---|:---|:---|\n"
        for s in perf_stats:
            log_md += f"| {s['page']} | {s['ocr']:.2f}s | {s['llm']:.2f}s | {s['total']:.2f}s | {s['f']} | {s['t']} |\n"
        
        (paths['reports'] / f"{file_stem}_processing_log.md").write_text(log_md, encoding='utf-8')
        (paths['reports'] / f"{file_stem}_validation_log.json").write_text(
            json.dumps(val_logs, indent=2, ensure_ascii=False), encoding='utf-8'
        )