import re
import logging
from typing import List, Tuple, Dict, Any

class TableProcessor:
    """处理HTML表格的校验和修正"""
    
    def __init__(self, llm_client=None):
        self.llm_client = llm_client
        self.logger = logging.getLogger('TableProcessor')

    def validate_table_structure(self, html_table: str) -> Tuple[bool, List[str]]:
        """
        检查HTML表格标签是否闭合，结构是否完整
        """
        errors = []
        # 1. 基础标签对齐检查
        tags_to_check = ['table', 'tr', 'td', 'th']
        for tag in tags_to_check:
            opening = len(re.findall(f'<{tag}', html_table, re.IGNORECASE))
            closing = len(re.findall(f'</{tag}>', html_table, re.IGNORECASE))
            if opening != closing:
                errors.append(f"标签 <{tag}> 不匹配: 开标签{opening}个, 闭标签{closing}个")

        # 2. 检查是否有实质内容
        cells = re.findall(r'<td.*?>(.*?)</td>', html_table, re.IGNORECASE | re.DOTALL)
        if not cells and 'table' in html_table:
            errors.append("检测到表格标签但未发现单元格内容")

        return len(errors) == 0, errors

    def process_markdown_tables(self, markdown_text: str, page_num: int = 1) -> Tuple[str, List[Dict]]:
        """
        从Markdown中识别HTML表格并尝试修正
        """
        # 正则匹配 <table>...</table> 块
        table_pattern = re.compile(r'<table.*?>.*?</table>', re.DOTALL | re.IGNORECASE)
        tables = list(table_pattern.finditer(markdown_text))
        
        corrections = []
        if not tables:
            return markdown_text, corrections

        self.logger.info(f"第{page_num}页发现 {len(tables)} 个表格")
        
        # 从后往前处理，避免字符串替换导致索引偏移
        result_text = markdown_text
        for match in reversed(tables):
            table_html = match.group()
            start, end = match.span()
            
            is_valid, errors = self.validate_table_structure(table_html)
            
            if not is_valid:
                self.logger.warning(f"表格结构异常: {errors}")
                
                if self.llm_client:
                    # 尝试调用LLM修正
                    corrected_table = self.llm_client.correct_with_llm(
                        problematic_content=table_html,
                        content_type="table",
                        context=f"错误信息: {', '.join(errors)}",
                        model="qwen2.5:7b-instruct-q4_K_M"
                    )
                    
                    if corrected_table and "<table>" in corrected_table:
                        # 清理LLM可能返回的Markdown代码块标签
                        corrected_table = re.sub(r'```html|```', '', corrected_table).strip()
                        result_text = result_text[:start] + corrected_table + result_text[end:]
                        corrections.append({
                            'page': page_num,
                            'original': table_html[:100] + "...",
                            'errors': errors,
                            'status': 'corrected'
                        })
                        self.logger.info("✅ 表格已通过LLM修正")
        
        return result_text, corrections