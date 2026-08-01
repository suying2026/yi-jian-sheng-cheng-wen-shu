"""创建示例 DOCX 模板"""
from docx import Document
from docx.shared import Pt
from docx.enum.text import WD_ALIGN_PARAGRAPH
import os

samples_dir = os.path.dirname(__file__)

def make_center_title(doc, text, size=18):
    p = doc.add_paragraph()
    p.alignment = WD_ALIGN_PARAGRAPH.CENTER
    r = p.add_run(text)
    r.bold = True
    r.font.size = Pt(size)

def new_doc():
    doc = Document()
    doc.styles['Normal'].font.name = 'SimSun'
    doc.styles['Normal'].font.size = Pt(12)
    return doc

# ─── 1. 授权委托书 ───────────────────────────────────────────────
doc = new_doc()
make_center_title(doc, '授权委托书')
doc.add_paragraph()

fields = [
    ('委托人：', '{{原告名称}}', True),
    ('性别：', '{{原告性别}}', True),
    ('  身份证号码：', '{{原告身份证号}}', True),
    ('住址：', '{{原告地址}}', True),
    ('联系电话：', '{{原告电话}}', True),
]
for label, var, bold in fields:
    p = doc.add_paragraph()
    p.add_run(label).bold = bold
    if var:
        p.add_run(var)

doc.add_paragraph()
p = doc.add_paragraph()
p.add_run('受托人：').bold = True
p.add_run('{{承办律师}}')
p = doc.add_paragraph()
p.add_run('工作单位：').bold = True
p.add_run('{{律所名称}}')

doc.add_paragraph()
p = doc.add_paragraph()
p.add_run('因')
p.add_run('{{案由}}').bold = True
p.add_run('一案，现委托上述受托人作为诉讼代理人。')

p = doc.add_paragraph()
p.add_run('对方当事人：').bold = True
p.add_run('{{被告名称}}')
p = doc.add_paragraph()
p.add_run('代理权限：').bold = True
p.add_run('{{代理权限}}')

doc.add_paragraph()
p = doc.add_paragraph()
p.alignment = WD_ALIGN_PARAGRAPH.RIGHT
p.add_run('委托人（签章）：').bold = True
p.add_run('{{原告名称}}')
p = doc.add_paragraph()
p.alignment = WD_ALIGN_PARAGRAPH.RIGHT
p.add_run('日期：').bold = True
p.add_run('{{签约日期}}')
doc.save(os.path.join(samples_dir, '授权委托书模板.docx'))
print('✓ 授权委托书模板')

# ─── 2. 委托合同 ─────────────────────────────────────────────────
doc = new_doc()
make_center_title(doc, '民事法律服务合同')
doc.add_paragraph()
p = doc.add_paragraph()
p.add_run('合同编号：').bold = True
p.add_run('（{{合同编号年份}}）粤民字第{{合同编号序号}}号')

doc.add_paragraph()
p = doc.add_paragraph()
p.add_run('甲方（委托人）：').bold = True
p.add_run('{{原告名称}}')
p = doc.add_paragraph()
p.add_run('证件号：').bold = True
p.add_run('{{原告身份证号}}')
p = doc.add_paragraph()
p.add_run('地址：').bold = True
p.add_run('{{原告地址}}')
p = doc.add_paragraph()
p.add_run('电话：').bold = True
p.add_run('{{原告电话}}')

doc.add_paragraph()
p = doc.add_paragraph()
p.add_run('乙方（受托人）：').bold = True
p.add_run('{{律所名称}}')
p = doc.add_paragraph()
p.add_run('承办律师：').bold = True
p.add_run('{{承办律师}}')

doc.add_paragraph()
p = doc.add_paragraph()
p.add_run('第一条  委托事项').bold = True
p = doc.add_paragraph()
p.add_run('甲方因与')
p.add_run('{{被告名称}}').bold = True
p.add_run('之间的')
p.add_run('{{案由}}').bold = True
p.add_run('纠纷一案，委托乙方代理。')
p = doc.add_paragraph()
p.add_run('代理程序：').bold = True
p.add_run('{{代理程序}}')
p = doc.add_paragraph()
p.add_run('涉及标的：').bold = True
p.add_run('{{标的额}}元')

doc.add_paragraph()
p = doc.add_paragraph()
p.add_run('第二条  律师费').bold = True
p = doc.add_paragraph()
p.add_run('律师费共计人民币')
p.add_run('{{律师费大写}}').bold = True
p.add_run('（¥')
p.add_run('{{律师费小写}}').bold = True
p.add_run('）。')

doc.add_paragraph()
p = doc.add_paragraph()
p.alignment = WD_ALIGN_PARAGRAPH.RIGHT
p.add_run('甲方（签章）：').bold = True
p.add_run('{{原告名称}}')
p = doc.add_paragraph()
p.alignment = WD_ALIGN_PARAGRAPH.RIGHT
p.add_run('乙方（签章）：').bold = True
p.add_run('{{律所名称}}')
p = doc.add_paragraph()
p.alignment = WD_ALIGN_PARAGRAPH.RIGHT
p.add_run('日期：').bold = True
p.add_run('{{签约日期}}')
doc.save(os.path.join(samples_dir, '委托合同模板.docx'))
print('✓ 委托合同模板')

# ─── 3. 法定代表人身份证明书 ───────────────────────────────────
doc = new_doc()
make_center_title(doc, '法定代表人身份证明书')
doc.add_paragraph()
p = doc.add_paragraph()
p.add_run('兹证明')
p.add_run('{{原告名称}}').bold = True
p.add_run('的法定代表人。')
p = doc.add_paragraph()
p.add_run('法定代表人姓名：').bold = True
p.add_run('{{原告法定代表人}}')
p = doc.add_paragraph()
p.add_run('身份证号：').bold = True
p.add_run('{{原告法定代表人身份证号}}')
p = doc.add_paragraph()
p.add_run('职务：').bold = True
p.add_run('{{原告法定代表人职务}}')
doc.add_paragraph()
p = doc.add_paragraph()
p.alignment = WD_ALIGN_PARAGRAPH.RIGHT
p.add_run('公司（盖章）：').bold = True
p = doc.add_paragraph()
p.alignment = WD_ALIGN_PARAGRAPH.RIGHT
p.add_run('日期：').bold = True
p.add_run('{{签约日期}}')
doc.save(os.path.join(samples_dir, '法定代表人身份证明书模板.docx'))
print('✓ 法定代表人身份证明书模板')

# ─── 4. 送达地址确认书 ─────────────────────────────────────────
doc = new_doc()
make_center_title(doc, '送达地址确认书')
doc.add_paragraph()
p = doc.add_paragraph()
p.add_run('当事人：').bold = True
p.add_run('{{原告名称}}')
p = doc.add_paragraph()
p.add_run('案由：').bold = True
p.add_run('{{案由}}')
doc.add_paragraph()
p = doc.add_paragraph()
p.add_run('送达地址：').bold = True
p.add_run('{{原告地址}}')
p = doc.add_paragraph()
p.add_run('联系电话：').bold = True
p.add_run('{{原告电话}}')
p = doc.add_paragraph()
p.add_run('收件人：').bold = True
p.add_run('{{原告名称}}')
doc.add_paragraph()
p = doc.add_paragraph()
p.add_run('对方当事人：').bold = True
p.add_run('{{被告名称}}')
p = doc.add_paragraph()
p.add_run('对方地址：').bold = True
p.add_run('{{被告地址}}')
p = doc.add_paragraph()
p.add_run('对方电话：').bold = True
p.add_run('{{被告电话}}')
doc.add_paragraph()
p = doc.add_paragraph()
p.alignment = WD_ALIGN_PARAGRAPH.RIGHT
p.add_run('确认人：').bold = True
p.add_run('{{原告名称}}')
p = doc.add_paragraph()
p.alignment = WD_ALIGN_PARAGRAPH.RIGHT
p.add_run('日期：').bold = True
p.add_run('{{签约日期}}')
doc.save(os.path.join(samples_dir, '送达地址确认书模板.docx'))
print('✓ 送达地址确认书模板')

print('\n✅ 全部示例模板创建完成')
