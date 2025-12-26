import re
from lxml import html, etree

class TableValidator:
    """校验HTML表格的完整性"""
    
    @staticmethod
    def validate_table_html(html_str):
        errors = []
        try:
            # 1. 检查是否是完整的表格结构
            if not re.search(r'<table[^>]*>.*</table>', html_str, re.DOTALL):
                errors.append("未找到完整的<table>标签对")
            
            # 2. 使用lxml解析检查标签闭合
            parser = html.HTMLParser()
            tree = html.fromstring(html_str, parser=parser)
            
            # 3. 检查是否有空行或空单元格
            rows = tree.xpath('//tr')
            if not rows:
                errors.append("表格中没有行(tr)")
            for i, row in enumerate(rows):
                cells = row.xpath('./td|./th')
                if not cells:
                    errors.append(f"第{i+1}行没有单元格")
                    
        except etree.XMLSyntaxError as e:
            errors.append(f"HTML语法错误: {e}")
        
        return errors

class FormulaValidator:
    """校验LaTeX公式的基本语法"""
    
    @staticmethod
    def validate_latex(latex_str):
        errors = []
        # 简单但有效的检查
        if not latex_str.strip():
            errors.append("公式内容为空")
        
        # 检查常见的未闭合符号
        if latex_str.count('{') != latex_str.count('}'):
            errors.append("花括号 {} 未闭合")
        if latex_str.count('[') != latex_str.count(']'):
            errors.append("方括号 [] 未闭合")
        
        # 检查是否包含数学环境标志
        math_envs = [r'\begin{equation}', r'\[', r'\(', r'$$']
        if not any(env in latex_str for env in math_envs):
            # 这可能不是错误，只是提醒
            pass
            
        return errors