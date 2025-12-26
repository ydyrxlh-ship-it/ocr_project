# examples/process_single.py
from src.controllers.complete_processor import CompletePDFProcessor
from pathlib import Path
import yaml
import sys

def load_config():
    with open('configs/paths.yaml', 'r', encoding='utf-8') as f:
        return yaml.safe_load(f)

def main():
    config = load_config()
    
    # 创建处理器
    processor = CompletePDFProcessor(
        ocr_service_url=config['services']['ocr_service_url'],
        llm_base_url=config['services']['llm_service_url']
    )
    
    # 处理单个PDF
    pdf_path = Path("./input/sample.pdf")
    output_dir = Path(config['paths']['output_dir']) / pdf_path.stem
    
    result = processor.process_pdf_complete(
        pdf_path=pdf_path,
        output_dir=output_dir,
        llm_model=config['processing']['default_llm_model']
    )
    
    print(f"处理完成！输出目录: {output_dir}")

if __name__ == '__main__':
    main()