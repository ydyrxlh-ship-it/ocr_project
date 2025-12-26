#!/usr/bin/env python3
"""
多页PDF完整处理脚本 - 解决图片保存问题
"""
import sys
import base64
import json
from pathlib import Path
import tempfile
import time
from typing import List, Dict, Any

# 设置项目路径
current_dir = Path(__file__).parent
project_root = current_dir.parent  # tests在项目根目录下
sys.path.insert(0, str(project_root))

try:
    from src.processors.pdf_processor import PDFProcessor
    from src.processors.ocr_client import OCRServiceClient
    from src.utils.logger import setup_logger
    print("✅ 所有模块导入成功")
except ImportError as e:
    print(f"❌ 模块导入失败: {e}")
    sys.exit(1)

class MultiPagePDFProcessor:
    def __init__(self):
        self.logger = setup_logger("multi_page_processor")
        self.ocr_client = OCRServiceClient("http://127.0.0.1:10800/layout-parsing")
    
    def process_pdf(self, pdf_path: Path, output_dir: Path):
        """
        处理完整的PDF文件（所有页面）
        
        返回: 每页的处理结果列表
        """
        self.logger.info(f"开始处理PDF: {pdf_path.name}")
        
        # 1. PDF转图片
        pdf_proc = PDFProcessor()
        temp_img_dir = Path(tempfile.mkdtemp(prefix="ocr_full_"))
        
        try:
            # 转换所有页面为图片
            image_paths = pdf_proc.pdf_to_images(pdf_path, temp_img_dir, dpi=200)
            self.logger.info(f"PDF转换为 {len(image_paths)} 张图片")
            
            if not image_paths:
                self.logger.error("未生成任何图片")
                return []
            
            # 2. 处理每一页
            all_results = []
            for page_num, img_path in enumerate(image_paths, 1):
                self.logger.info(f"处理第 {page_num}/{len(image_paths)} 页")
                
                page_result = self.process_single_page(
                    img_path=img_path,
                    page_num=page_num,
                    total_pages=len(image_paths),
                    output_dir=output_dir
                )
                
                all_results.append(page_result)
                
                # 可选：添加延迟避免服务过载
                if page_num < len(image_paths):
                    time.sleep(0.5)
            
            # 3. 合并所有页面结果
            self.merge_pages_results(all_results, pdf_path, output_dir)
            
            return all_results
            
        finally:
            # 清理临时文件
            import shutil
            if temp_img_dir.exists():
                shutil.rmtree(temp_img_dir)
                self.logger.info(f"清理临时目录: {temp_img_dir}")
    
    def process_single_page(self, img_path: Path, page_num: int, 
                          total_pages: int, output_dir: Path) -> Dict[str, Any]:
        """
        处理单页图片，提取文本和图片
        """
        page_result = {
            'page_num': page_num,
            'image_path': str(img_path),
            'text_content': '',
            'images': {},  # 保存的图片文件路径
            'tables': [],
            'formulas': []
        }
        
        try:
            # 调用OCR服务
            ocr_response = self.ocr_client.ocr_image(img_path, use_layout=True)
            
            if not ocr_response or 'errorCode' in ocr_response and ocr_response['errorCode'] != 0:
                self.logger.error(f"第{page_num}页OCR失败: {ocr_response.get('errorMsg', 'Unknown error')}")
                return page_result
            
            # 解析响应
            if 'result' in ocr_response and 'layoutParsingResults' in ocr_response['result']:
                layouts = ocr_response['result']['layoutParsingResults']
                
                for layout_idx, layout in enumerate(layouts):
                    # 提取文本内容
                    if 'markdown' in layout and 'text' in layout['markdown']:
                        text = layout['markdown']['text']
                        page_result['text_content'] = text
                        
                        # 保存Markdown文件
                        md_filename = f"page_{page_num:03d}_layout_{layout_idx+1}.md"
                        md_path = output_dir / "markdown" / md_filename
                        md_path.parent.mkdir(parents=True, exist_ok=True)
                        
                        with open(md_path, 'w', encoding='utf-8') as f:
                            f.write(text)
                        
                        self.logger.info(f"第{page_num}页Markdown已保存: {md_path.name}")
                    
                    # 提取并保存图片
                    page_result['images'] = self.extract_and_save_images(
                        layout=layout,
                        page_num=page_num,
                        layout_idx=layout_idx,
                        output_dir=output_dir
                    )
            
            # 保存完整的OCR响应（用于调试）
            debug_file = output_dir / "debug" / f"page_{page_num:03d}_response.json"
            debug_file.parent.mkdir(parents=True, exist_ok=True)
            with open(debug_file, 'w', encoding='utf-8') as f:
                json.dump(ocr_response, f, indent=2, ensure_ascii=False)
            
            return page_result
            
        except Exception as e:
            self.logger.error(f"第{page_num}页处理失败: {e}")
            import traceback
            traceback.print_exc()
            return page_result
    
def extract_and_save_images(self, layout: Dict, page_num: int, 
                          layout_idx: int, output_dir: Path) -> Dict[str, str]:
    """
    修复版：从OCR响应中提取图片并保存到文件
    """
    saved_images = {}
    img_output_dir = output_dir / "images" / f"page_{page_num:03d}"
    img_output_dir.mkdir(parents=True, exist_ok=True)
    
    # 情况1: outputImages中的Base64图片（纯Base64字符串）
    if 'outputImages' in layout and layout['outputImages']:
        for img_name, img_data in layout['outputImages'].items():
            if isinstance(img_data, str):
                # 检查是否是Base64字符串（常见特征）
                is_base64 = False
                
                # 方法1: 检查是否包含常见Base64字符且长度足够
                if len(img_data) > 100 and all(c in 'ABCDEFGHIJKLMNOPQRSTUVWXYZabcdefghijklmnopqrstuvwxyz0123456789+/=' for c in img_data[:100]):
                    is_base64 = True
                
                # 方法2: 尝试解码验证
                try:
                    import base64
                    # 尝试解码前100个字符
                    test_data = img_data[:100] + '=' * (4 - len(img_data[:100]) % 4)
                    base64.b64decode(test_data)
                    is_base64 = True
                except:
                    pass
                
                if is_base64:
                    try:
                        # 确定文件类型（通过Base64的前几个字符判断）
                        if img_data.startswith('/9j/') or img_data.startswith('/9j/'):
                            ext = 'jpg'
                            img_bytes = base64.b64decode(img_data)
                        elif img_data.startswith('iVBORw0KGgo'):
                            ext = 'png'
                            img_bytes = base64.b64decode(img_data)
                        else:
                            # 默认当作jpg处理
                            ext = 'jpg'
                            img_bytes = base64.b64decode(img_data)
                        
                        # 生成文件名
                        img_filename = f"layout_{layout_idx+1}_{img_name}.{ext}"
                        img_path = img_output_dir / img_filename
                        
                        # 保存图片
                        with open(img_path, 'wb') as f:
                            f.write(img_bytes)
                        
                        saved_images[img_name] = str(img_path)
                        self.logger.info(f"✅ 保存Base64图片: {img_filename} ({len(img_bytes)/1024:.1f} KB)")
                        
                        # 验证图片是否有效
                        try:
                            from PIL import Image
                            with Image.open(img_path) as img:
                                img.verify()  # 验证图片完整性
                            self.logger.debug(f"图片验证通过: {img_filename}")
                        except Exception as e:
                            self.logger.warning(f"图片验证失败但已保存: {img_filename}, 错误: {e}")
                            
                    except Exception as e:
                        self.logger.error(f"Base64图片解码失败 {img_name}: {e}")
                else:
                    self.logger.info(f"非Base64图片数据: {img_name}, 内容: {img_data[:50]}...")
    
    # 情况2: markdown中的图片引用（这些可能是内嵌图片的引用）
    elif 'markdown' in layout and 'images' in layout['markdown']:
        images = layout['markdown']['images']
        if isinstance(images, dict):
            for img_key, img_ref in images.items():
                # img_ref可能是文件名或相对路径
                saved_images[img_key] = img_ref
                self.logger.info(f"图片引用: {img_key} -> {img_ref}")
    
    return saved_images
    
    def merge_pages_results(self, all_results: List[Dict], pdf_path: Path, output_dir: Path):
        """
        合并所有页面的处理结果
        """
        # 1. 合并Markdown
        merged_md = f"# {pdf_path.stem}\n\n"
        merged_md += f"**处理时间**: {time.strftime('%Y-%m-%d %H:%M:%S')}\n"
        merged_md += f"**总页数**: {len(all_results)}\n\n"
        
        for result in all_results:
            if result['text_content']:
                merged_md += f"## 第 {result['page_num']} 页\n\n"
                merged_md += result['text_content'] + "\n\n"
        
        # 保存合并的Markdown
        merged_md_path = output_dir / f"{pdf_path.stem}_merged.md"
        with open(merged_md_path, 'w', encoding='utf-8') as f:
            f.write(merged_md)
        
        self.logger.info(f"合并的Markdown已保存: {merged_md_path.name}")
        
        # 2. 生成处理报告
        report = {
            'pdf_file': str(pdf_path),
            'total_pages': len(all_results),
            'processed_pages': len([r for r in all_results if r['text_content']]),
            'total_images': sum(len(r['images']) for r in all_results),
            'pages': all_results,
            'timestamp': time.strftime('%Y-%m-%d %H:%M:%S')
        }
        
        report_path = output_dir / f"{pdf_path.stem}_report.json"
        with open(report_path, 'w', encoding='utf-8') as f:
            json.dump(report, f, indent=2, ensure_ascii=False, default=str)
        
        self.logger.info(f"处理报告已保存: {report_path.name}")

def main():
    """主函数"""
    print("🚀 PaddleOCR-VL 多页PDF完整处理")
    print("="*60)
    
    # 配置路径
    test_pdf = Path("/mnt/d/1-文件/知识库文件/25财管02.pdf")  # 多页PDF
    output_base = project_root / "output" / "multi_page_test"
    output_base.mkdir(parents=True, exist_ok=True)
    
    print(f"输入PDF: {test_pdf}")
    print(f"输出目录: {output_base}")
    
    if not test_pdf.exists():
        print(f"❌ 测试文件不存在: {test_pdf}")
        return
    
    # 创建处理器并运行
    processor = MultiPagePDFProcessor()
    
    start_time = time.time()
    results = processor.process_pdf(test_pdf, output_base)
    total_time = time.time() - start_time
    
    # 输出统计信息
    print("\n" + "="*60)
    print("📊 处理统计")
    print("="*60)
    print(f"PDF文件: {test_pdf.name}")
    print(f"总页数: {len(results)}")
    print(f"成功处理: {len([r for r in results if r['text_content']])}")
    print(f"总耗时: {total_time:.2f}秒")
    print(f"平均每页: {total_time/len(results):.2f}秒" if results else "N/A")
    print(f"\n输出文件保存在: {output_base}")
    print(f"  1. markdown/ - 每页的Markdown文件")
    print(f"  2. images/ - 提取的图片文件")
    print(f"  3. debug/ - 原始OCR响应（用于分析）")
    print(f"  4. {test_pdf.stem}_merged.md - 合并的完整文档")
    print(f"  5. {test_pdf.stem}_report.json - 处理报告")

if __name__ == '__main__':
    main()