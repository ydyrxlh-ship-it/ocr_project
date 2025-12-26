# quick_image_check.py
import json
from pathlib import Path

# 加载你之前保存的debug响应
debug_file = Path("/home/lh/ocr_project/paddle_ocr_pipeline/debug_ocr_response.json")

if debug_file.exists():
    with open(debug_file, 'r', encoding='utf-8') as f:
        data = json.load(f)
    
    print("🔍 检查图片数据格式")
    print("="*60)
    
    if 'result' in data and 'layoutParsingResults' in data['result']:
        layout = data['result']['layoutParsingResults'][0]
        
        # 检查outputImages
        if 'outputImages' in layout and layout['outputImages']:
            print("✅ 找到 outputImages")
            for key, value in layout['outputImages'].items():
                print(f"  {key}: ", end="")
                if isinstance(value, str):
                    if value.startswith('data:image'):
                        print(f"Base64图片 (前100字符): {value[:100]}...")
                    else:
                        print(f"字符串: {value[:50]}...")
                else:
                    print(f"类型: {type(value)}")
        
        # 检查markdown中的images
        if 'markdown' in layout and 'images' in layout['markdown']:
            print("\n✅ 找到 markdown.images")
            images = layout['markdown']['images']
            if isinstance(images, dict):
                for key, value in images.items():
                    print(f"  {key}: {value}")
            
        # 如果没有找到图片数据
        if 'outputImages' not in layout and ('markdown' not in layout or 'images' not in layout['markdown']):
            print("⚠️ 未找到图片数据")
            print("可用的键:", list(layout.keys()))
else:
    print(f"❌ 文件不存在: {debug_file}")