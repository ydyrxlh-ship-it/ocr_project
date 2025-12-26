# tests/test_simple.py
#!/usr/bin/env python3
"""简化测试脚本"""
import sys
from pathlib import Path

# 手动添加路径
current_dir = Path(__file__).parent
project_root = current_dir.parent
sys.path.insert(0, str(project_root))

import yaml
from src.controllers.complete_processor import CompletePDFProcessor
from src.utils.logger import setup_logger

def test_single_file():
    """测试单个PDF文件处理"""
    print("🧪 开始单文件处理测试")
    print("=" * 60)
    
    # 创建测试PDF路径（使用虚拟文件或实际文件）
    # 这里使用一个虚拟路径，您需要修改为实际文件
    test_pdf = Path("/mnt/d/1-文件/知识库文件/25财管02.pdf")  # 修改为您的实际文件路径
    
    if not test_pdf.exists():
        print(f"❌ 测试文件不存在: {test_pdf}")
        print("请修改 test_pdf 变量为实际存在的PDF文件路径")
        return
    
    print(f"📄 测试PDF: {test_pdf}")
    print(f"📂 文件大小: {test_pdf.stat().st_size / 1024 / 1024:.2f} MB")
    
    # 输出目录
    output_dir = project_root / "output" / "test_run"
    output_dir.mkdir(parents=True, exist_ok=True)
    
    print(f"📁 输出目录: {output_dir}")
    
    try:
        # 加载配置
        config_path = project_root / "configs" / "paths.yaml"
        if config_path.exists():
            with open(config_path, 'r', encoding='utf-8') as f:
                config = yaml.safe_load(f)
        else:
            print("⚠️  配置文件不存在，使用默认配置")
            config = {
                'services': {
                    'ocr_service_url': 'http://127.0.0.1:10800/layout-parsing',
                    'llm_service_url': 'http://172.19.160.1:11434'
                }
            }
        
        print("\n⚙️  系统配置:")
        print(f"  OCR服务: {config['services']['ocr_service_url']}")
        print(f"  LLM服务: {config['services']['llm_service_url']}")
        
        # 创建处理器
        print("\n🚀 初始化处理器...")
        processor = CompletePDFProcessor(
            ocr_service_url=config['services']['ocr_service_url'],
            llm_base_url=config['services']['llm_service_url']
        )
        
        # 配置处理器
        processor.enable_formula_correction = True
        processor.enable_table_correction = True
        processor.enable_image_extraction = True
        processor.save_multiple_formats = True
        
        print("✅ 处理器初始化完成")
        print(f"  公式修正: {'启用' if processor.enable_formula_correction else '禁用'}")
        print(f"  表格修正: {'启用' if processor.enable_table_correction else '禁用'}")
        print(f"  图片提取: {'启用' if processor.enable_image_extraction else '禁用'}")
        print(f"  多格式输出: {'启用' if processor.save_multiple_formats else '禁用'}")
        
        # 处理PDF
        print("\n🔧 开始处理PDF...")
        result = processor._process_single_page_complete(
            pdf_path=test_pdf,
            output_dir=output_dir,
            llm_model="qwen2.5:7b-instruct-q4_K_M"
        )
        
        print("\n" + "=" * 60)
        print("📊 处理结果")
        print("=" * 60)
        
        if result:
            print("✅ 处理成功！")
            print(f"\n📋 统计信息:")
            print(f"  PDF文件: {result.get('file_name')}")
            print(f"  总页数: {result.get('total_pages')}")
            print(f"  成功页数: {result.get('successful_pages')}")
            print(f"  公式修正: {result.get('total_formula_corrections')} 处")
            print(f"  表格修正: {result.get('total_table_corrections')} 处")
            print(f"  提取图片: {result.get('total_images_extracted')} 张")
            print(f"  总耗时: {result.get('processing_time_seconds', 0):.1f} 秒")
            print(f"  平均每页: {result.get('average_time_per_page', 0):.2f} 秒")
            
            print(f"\n📁 输出目录结构:")
            for item in output_dir.iterdir():
                if item.is_dir():
                    print(f"  ├── {item.name}/")
                    for subitem in item.iterdir():
                        if subitem.is_file():
                            size = subitem.stat().st_size / 1024
                            print(f"  │   ├── {subitem.name} ({size:.1f} KB)")
                        else:
                            print(f"  │   ├── {subitem.name}/")
                else:
                    size = item.stat().st_size / 1024
                    print(f"  ├── {item.name} ({size:.1f} KB)")
            
            print(f"\n📄 主要输出文件:")
            if 'formats' in result:
                for format_name, format_path in result['formats'].items():
                    print(f"  {format_name}: {format_path}")
        else:
            print("❌ 处理失败！")
            
    except Exception as e:
        print(f"\n💥 发生错误: {e}")
        import traceback
        traceback.print_exc()

def test_service_connection():
    """测试服务连接"""
    print("\n🔗 测试服务连接")
    print("-" * 40)
    
    import requests
    
    # 测试OCR服务
    ocr_url = "http://127.0.0.1:10800"
    try:
        response = requests.get(ocr_url, timeout=5)
        if response.status_code == 200:
            print(f"✅ OCR服务正常: {ocr_url}")
        else:
            print(f"⚠️  OCR服务返回异常状态码: {response.status_code}")
    except Exception as e:
        print(f"❌ OCR服务连接失败: {e}")
    
    # 测试LLM服务
    llm_url = "http://172.19.160.1:11434"
    try:
        response = requests.get(f"{llm_url}/api/tags", timeout=5)
        if response.status_code == 200:
            models = response.json().get('models', [])
            print(f"✅ LLM服务正常: {llm_url}")
            if models:
                print(f"   可用模型: {', '.join([m.get('name', '') for m in models[:3]])}")
        else:
            print(f"⚠️  LLM服务返回异常状态码: {response.status_code}")
    except Exception as e:
        print(f"❌ LLM服务连接失败: {e}")

if __name__ == '__main__':
    print("PaddleOCR-VL 本地部署测试")
    print("=" * 60)
    
    # 测试服务连接
    test_service_connection()
    
    print("\n")
    
    # 测试单文件处理
    test_single_file()