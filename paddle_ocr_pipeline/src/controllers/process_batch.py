# examples/process_batch.py
from src.controllers.parallel_processor import ParallelPDFProcessor
from pathlib import Path
import yaml

def main():
    # 加载配置
    with open('configs/paths.yaml', 'r', encoding='utf-8') as f:
        config = yaml.safe_load(f)
    
    # 创建并行处理器
    processor = ParallelPDFProcessor(
        ocr_service_url=config['services']['ocr_service_url'],
        llm_base_url=config['services']['llm_service_url'],
        max_ocr_workers=config['processing']['max_ocr_workers'],
        max_llm_workers=config['processing']['max_llm_workers'],
        max_cpu_workers=config['processing']['max_cpu_workers']
    )
    
    # 查找所有PDF文件
    input_dir = Path("./input_pdfs")
    pdf_files = list(input_dir.rglob("*.pdf")) + list(input_dir.rglob("*.PDF"))
    
    print(f"找到 {len(pdf_files)} 个PDF文件")
    
    # 批量处理
    output_base_dir = Path(config['paths']['batch_output_dir'])
    
    result = processor.process_large_batch(
        pdf_files=pdf_files,
        output_base_dir=output_base_dir,
        batch_size=config['processing']['batch_size']
    )
    
    print(f"批量处理完成！成功率: {result['success_rate']}%")
    print(f"详细报告: {output_base_dir}/batch_report_*.json")

if __name__ == '__main__':
    main()