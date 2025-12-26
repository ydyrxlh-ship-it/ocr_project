# src/controllers/parallel_processor.py
import concurrent.futures
import threading
import queue
import time
from typing import List, Dict, Any, Optional, Callable
from pathlib import Path
from tqdm import tqdm
import numpy as np

from src.utils.logger import setup_logger

class ParallelPDFProcessor:
    """并行PDF处理器，优化GPU和CPU利用率"""
    
    def __init__(self, ocr_service_url: str, llm_base_url: str = "http://172.19.160.1:11434",
                 max_ocr_workers: int = 4, max_llm_workers: int = 2, max_cpu_workers: int = 8):
        self.logger = setup_logger("parallel_processor")
        
        self.ocr_service_url = ocr_service_url
        self.llm_base_url = llm_base_url
        
        # 并行配置
        self.max_ocr_workers = max_ocr_workers  # OCR任务并行数
        self.max_llm_workers = max_llm_workers  # LLM修正并行数
        self.max_cpu_workers = max_cpu_workers  # CPU密集型任务并行数
        
        self.logger.info(
            f"并行处理器初始化: OCR={max_ocr_workers} workers, "
            f"LLM={max_llm_workers} workers, CPU={max_cpu_workers} workers"
        )
    
    def process_large_batch(self, pdf_files: List[Path], output_base_dir: Path,
                          batch_size: int = 10) -> Dict[str, Any]:
        """
        处理大批量PDF文件，分批次处理避免内存溢出
        
        参数:
            pdf_files: PDF文件列表
            output_base_dir: 输出基础目录
            batch_size: 每批处理文件数
        """
        total_files = len(pdf_files)
        batches = [pdf_files[i:i + batch_size] for i in range(0, total_files, batch_size)]
        
        self.logger.info(f"开始处理 {total_files} 个文件，分为 {len(batches)} 批，每批 {batch_size} 个")
        
        all_results = []
        failed_files = []
        
        # 为每批创建独立的输出目录
        timestamp = time.strftime("%Y%m%d_%H%M%S")
        
        for batch_idx, batch_files in enumerate(batches, 1):
            batch_start_time = time.time()
            self.logger.info(f"处理第 {batch_idx}/{len(batches)} 批，共 {len(batch_files)} 个文件")
            
            # 批处理输出目录
            batch_output_dir = output_base_dir / f"batch_{batch_idx:03d}_{timestamp}"
            batch_output_dir.mkdir(parents=True, exist_ok=True)
            
            # 处理当前批次
            batch_results = self._process_batch_parallel(batch_files, batch_output_dir)
            
            # 收集结果
            all_results.extend(batch_results)
            
            # 记录失败文件
            for result in batch_results:
                if result.get('status') != 'success':
                    failed_files.append(result)
            
            batch_time = time.time() - batch_start_time
            self.logger.info(f"第 {batch_idx} 批处理完成，耗时 {batch_time:.1f}秒")
            
            # 批次间休息，避免过热
            if batch_idx < len(batches):
                time.sleep(5)  # 休息5秒
        
        # 生成批量报告
        final_report = self._generate_final_batch_report(
            all_results=all_results,
            failed_files=failed_files,
            output_base_dir=output_base_dir,
            timestamp=timestamp
        )
        
        return final_report
    
    def _process_batch_parallel(self, pdf_files: List[Path], output_dir: Path) -> List[Dict[str, Any]]:
        """并行处理一批PDF文件"""
        from src.controllers.complete_processor import CompletePDFProcessor
        
        # 创建任务队列
        task_queue = queue.Queue()
        for pdf_file in pdf_files:
            task_queue.put(pdf_file)
        
        # 结果列表和锁
        results = []
        results_lock = threading.Lock()
        
        # 进度条
        progress_bar = tqdm(total=len(pdf_files), desc="并行处理", unit="file")
        
        def worker(worker_id: int):
            """工作线程函数"""
            nonlocal results, progress_bar
            
            # 每个worker有自己的处理器实例（避免线程安全问题）
            processor = CompletePDFProcessor(
                ocr_service_url=self.ocr_service_url,
                llm_base_url=self.llm_base_url
            )
            
            # 配置处理器
            processor.enable_formula_correction = True
            processor.enable_table_correction = True
            processor.enable_image_extraction = True
            processor.save_multiple_formats = True
            
            while True:
                try:
                    # 获取任务（非阻塞）
                    pdf_file = task_queue.get_nowait()
                except queue.Empty:
                    break  # 队列为空，退出
                
                try:
                    # 为每个文件创建独立的输出目录
                    file_output_dir = output_dir / pdf_file.stem
                    
                    self.logger.debug(f"Worker {worker_id} 处理: {pdf_file.name}")
                    
                    # 处理文件
                    result = processor.process_pdf_complete(
                        pdf_path=pdf_file,
                        output_dir=file_output_dir,
                        llm_model="qwen2.5:7b-instruct-q4_K_M"
                    )
                    
                    # 添加文件信息
                    if result:
                        result['file'] = str(pdf_file)
                        result['status'] = 'success'
                    else:
                        result = {
                            'file': str(pdf_file),
                            'status': 'failed',
                            'error': '处理返回空结果'
                        }
                    
                except Exception as e:
                    self.logger.error(f"Worker {worker_id} 处理失败 {pdf_file.name}: {e}")
                    result = {
                        'file': str(pdf_file),
                        'status': 'failed',
                        'error': str(e)
                    }
                
                # 保存结果
                with results_lock:
                    results.append(result)
                    progress_bar.update(1)
                
                # 标记任务完成
                task_queue.task_done()
        
        # 创建工作线程
        threads = []
        num_workers = min(self.max_ocr_workers, len(pdf_files))
        
        for i in range(num_workers):
            thread = threading.Thread(target=worker, args=(i,), daemon=True)
            thread.start()
            threads.append(thread)
        
        # 等待所有线程完成
        for thread in threads:
            thread.join()
        
        progress_bar.close()
        
        return results
    
    def _generate_final_batch_report(self, all_results: List[Dict], failed_files: List[Dict],
                                   output_base_dir: Path, timestamp: str) -> Dict[str, Any]:
        """生成最终批量处理报告"""
        total_files = len(all_results)
        successful_files = len([r for r in all_results if r.get('status') == 'success'])
        failed_count = len(failed_files)
        
        # 计算总页数和处理时间
        total_pages = 0
        total_processing_time = 0
        total_formula_corrections = 0
        total_table_corrections = 0
        
        for result in all_results:
            if result.get('status') == 'success':
                total_pages += result.get('total_pages', 0)
                total_processing_time += result.get('processing_time_seconds', 0)
                total_formula_corrections += result.get('total_formula_corrections', 0)
                total_table_corrections += result.get('total_table_corrections', 0)
        
        report = {
            'batch_id': timestamp,
            'total_files': total_files,
            'successful_files': successful_files,
            'failed_files': failed_count,
            'success_rate': round(successful_files / total_files * 100, 2) if total_files > 0 else 0,
            'total_pages_processed': total_pages,
            'total_processing_time_hours': round(total_processing_time / 3600, 2),
            'total_formula_corrections': total_formula_corrections,
            'total_table_corrections': total_table_corrections,
            'average_pages_per_file': round(total_pages / successful_files, 1) if successful_files > 0 else 0,
            'average_time_per_file_minutes': round(total_processing_time / total_files / 60, 1) if total_files > 0 else 0,
            'output_directory': str(output_base_dir),
            'failed_file_list': [
                {
                    'file': f['file'],
                    'error': f.get('error', '未知错误')
                }
                for f in failed_files[:50]  # 只保存前50个失败文件
            ],
            'timestamp': time.strftime('%Y-%m-%d %H:%M:%S'),
            'performance_metrics': {
                'ocr_workers': self.max_ocr_workers,
                'llm_workers': self.max_llm_workers,
                'cpu_workers': self.max_cpu_workers
            }
        }
        
        # 保存报告
        report_file = output_base_dir / f"batch_report_{timestamp}.json"
        import json
        with open(report_file, 'w', encoding='utf-8') as f:
            json.dump(report, f, indent=2, ensure_ascii=False)
        
        # 生成文本摘要
        summary_file = output_base_dir / f"batch_summary_{timestamp}.txt"
        with open(summary_file, 'w', encoding='utf-8') as f:
            f.write("=" * 80 + "\n")
            f.write("批量处理报告摘要\n")
            f.write("=" * 80 + "\n\n")
            f.write(f"批次ID: {timestamp}\n")
            f.write(f"处理时间: {report['timestamp']}\n")
            f.write(f"总文件数: {total_files}\n")
            f.write(f"成功文件: {successful_files} ({report['success_rate']}%)\n")
            f.write(f"失败文件: {failed_count}\n")
            f.write(f"总处理页数: {total_pages}\n")
            f.write(f"总处理时间: {report['total_processing_time_hours']} 小时\n")
            f.write(f"公式修正总数: {total_formula_corrections}\n")
            f.write(f"表格修正总数: {total_table_corrections}\n")
            f.write(f"平均每文件页数: {report['average_pages_per_file']}\n")
            f.write(f"平均每文件处理时间: {report['average_time_per_file_minutes']} 分钟\n")
            f.write(f"输出目录: {output_base_dir}\n\n")
            
            if failed_files:
                f.write("主要失败文件:\n")
                for failed in failed_files[:10]:
                    f.write(f"  - {Path(failed['file']).name}: {failed.get('error', '未知错误')[:100]}...\n")
        
        self.logger.info(f"批量处理报告已保存: {report_file}")
        
        return report