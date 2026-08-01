"""DOCX 模板引擎：解析占位符、填充生成"""

import os
import re
from typing import Optional
from docxtpl import DocxTemplate


def parse_placeholders(docx_path: str) -> list[str]:
    """
    扫描 DOCX 模板中的所有 {{占位符}}，返回占位符名称列表。
    使用 docxtpl 的 get_undeclared_template_variables()，覆盖段落、表格、页眉页脚。
    """
    if not os.path.exists(docx_path):
        raise FileNotFoundError(f"模板文件不存在: {docx_path}")

    doc = DocxTemplate(docx_path)
    try:
        variables = doc.get_undeclared_template_variables()
        return sorted(variables)
    except Exception:
        # 兜底：手动扫描
        placeholders: set[str] = set()
        try:
            document = doc.get_docx()
            for para in document.paragraphs:
                _extract_from_text(para.text, placeholders)
            for table in document.tables:
                for row in table.rows:
                    for cell in row.cells:
                        for para in cell.paragraphs:
                            _extract_from_text(para.text, placeholders)
            for section in document.sections:
                for para in section.header.paragraphs:
                    _extract_from_text(para.text, placeholders)
                for para in section.footer.paragraphs:
                    _extract_from_text(para.text, placeholders)
        except Exception:
            pass
        return sorted(placeholders)


def _extract_from_text(text: str, placeholder_set: set[str]):
    """从文本中提取 {{变量}}"""
    matches = re.findall(r'\{\{(.+?)\}\}', text)
    for m in matches:
        placeholder_set.add(m.strip())


def fill_template(
    docx_path: str,
    data: dict[str, str],
    output_path: str,
) -> str:
    """
    填充模板并生成 DOCX 文件。

    Args:
        docx_path: 模板文件路径
        data: {占位符: 值} 字典
        output_path: 输出文件路径

    Returns:
        输出文件路径
    """
    if not os.path.exists(docx_path):
        raise FileNotFoundError(f"模板文件不存在: {docx_path}")

    doc = DocxTemplate(docx_path)
    doc.render(data)
    doc.save(output_path)
    return output_path


def get_template_info(docx_path: str) -> dict:
    """
    获取模板的详细信息（占位符列表 + 基本信息）。
    """
    placeholders = parse_placeholders(docx_path)
    filename = os.path.basename(docx_path)
    size = os.path.getsize(docx_path)

    # 按角色前缀分组
    categorized = {
        'plaintiff': [],
        'defendant': [],
        'third_party': [],
        'client': [],      # 委托人视角
        'trustee': [],     # 受托人视角
        'general': [],
    }

    for ph in placeholders:
        if ph.startswith('委托人'):
            categorized['client'].append(ph)
        elif ph.startswith('受托人'):
            categorized['trustee'].append(ph)
        elif ph.startswith('原告'):
            categorized['plaintiff'].append(ph[len('原告'):] or '原告')
        elif ph.startswith('被告'):
            categorized['defendant'].append(ph[len('被告'):] or '被告')
        elif ph.startswith('第三人'):
            categorized['third_party'].append(ph[len('第三人'):] or '第三人')
        else:
            categorized['general'].append(ph)

    return {
        'filename': filename,
        'path': docx_path,
        'size': size,
        'placeholders': placeholders,
        'count': len(placeholders),
        'categorized': categorized,
    }
