# tests/test_complete_processor.py
#!/usr/bin/env python3
"""测试完整的PDF处理流程"""
import sys
from pathlib import Path



# 设置项目路径
current_dir = Path(__file__).parent
project_root = current_dir.parent
sys.path.insert(0, str(project_root))

from src.controllers.complete_processor import CompletePDFProcessor

def main():
    print("🧪 测试完整PDF处理流程")
    print("="*60)
    
    # 配置
    test_pdf = Path("/mnt/d/1-文件/知识库文件/25财管02.pdf")
    output_dir = project_root / "output" / "complete_test"
    
    print(f"测试PDF: {test_pdf}")
    print(f"输出目录: {output_dir}")
    
    if not test_pdf.exists():
        print(f"❌ 文件不存在: {test_pdf}")
        return
    
    # 创建处理器
    processor = CompletePDFProcessor(
        ocr_service_url="http://127.0.0.1:10800/layout-parsing",
        llm_base_url="http://localhost:11434"
    )
    
    # 配置选项
    processor.enable_formula_correction = True
    processor.enable_image_extraction = True
    
    print("\n⚙️ 配置:")
    print(f"  - 公式修正: {'启用' if processor.enable_formula_correction else '禁用'}")
    print(f"  - 图片提取: {'启用' if processor.enable_image_extraction else '禁用'}")
    print(f"  - LLM模型: qwen2.5:7b-instruct-q4_K_M")
    
    print("\n🚀 开始处理...")
    print("-"*60)
    
    # 运行处理
    result = processor.process_pdf_complete(
        pdf_path=test_pdf,
        output_dir=output_dir,
        llm_model="qwen2.5:7b-instruct-q4_K_M"
    )
    
    print("\n" + "="*60)
    print("📊 最终结果")
    print("="*60)
    
    if result:
        print(f"✅ 处理成功！")
        print(f"\n📋 统计信息:")
        print(f"  PDF文件: {result.get('file_name')}")
        print(f"  文件大小: {result.get('file_size_mb', 0):.2f} MB")
        print(f"  总页数: {result.get('total_pages')}")
        print(f"  成功页数: {result.get('successful_pages')}")
        print(f"  公式修正: {result.get('total_formula_corrections')} 处")
        print(f"  提取图片: {result.get('total_extracted_images')} 张")
        print(f"  总耗时: {result.get('total_processing_time_seconds', 0):.1f} 秒")
        print(f"  平均每页: {result.get('average_time_per_page', 0):.2f} 秒")
        
        print(f"\n📁 输出目录结构:")
        print(f"  {output_dir}/")
        print(f"  ├── {Path(test_pdf).stem}_complete.md")
        print(f"  ├── markdown/ (每页的Markdown文件)")
        print(f"  ├── images/ (提取的图片)")
        print(f"  ├── corrections/ (公式修正记录)")
        print(f"  ├── reports/ (处理报告)")
        print(f"  └── debug/ (原始OCR响应)")
        
        print(f"\n📄 主要输出文件:")
        print(f"  完整文档: {output_dir}/{Path(test_pdf).stem}_complete.md")
        print(f"  处理报告: {output_dir}/reports/{Path(test_pdf).stem}_report.json")
        print(f"  处理摘要: {output_dir}/processing_summary.txt")
    else:
        print("❌ 处理失败！")

if __name__ == '__main__':
    main()