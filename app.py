"""一键生成文书 — Flask Web 应用"""

import os
import json
from datetime import datetime

from flask import (
    Flask, render_template, request, redirect, url_for,
    flash, send_from_directory, jsonify, session,
)

from core import (
    Case, Party, PartyRole, PartyType,
    storage, template_engine, mapper,
)

app = Flask(__name__)
app.secret_key = "legal-doc-gen-secret-key-2025"
app.config["MAX_CONTENT_LENGTH"] = 16 * 1024 * 1024  # 16MB max upload


# ─── 首页：Dashboard ──────────────────────────────────────────────

@app.route("/")
def index():
    cases = storage.list_cases()
    templates = storage.list_templates()
    output_files = storage.list_output_files()
    return render_template("index.html", cases=cases, templates=templates, output_files=output_files)


# ─── 模板管理 ─────────────────────────────────────────────────────

@app.route("/templates")
def list_templates():
    templates = storage.list_templates()
    return render_template("templates.html", templates=templates)


@app.route("/templates/upload", methods=["POST"])
def upload_template():
    if "file" not in request.files:
        flash("请选择文件", "danger")
        return redirect(url_for("list_templates"))

    file = request.files["file"]
    if file.filename == "":
        flash("请选择文件", "danger")
        return redirect(url_for("list_templates"))

    filename = file.filename or ""
    if not filename.lower().endswith(".docx"):
        flash("仅支持 .docx 格式的模板文件", "danger")
        return redirect(url_for("list_templates"))

    info = storage.save_template(file, filename)

    # 解析占位符 + 自动判断生成模式
    try:
        placeholders = template_engine.parse_placeholders(info["path"])
        storage.update_template_placeholders(info["id"], placeholders)
        mode = storage.detect_template_mode(placeholders)
        storage.update_template_settings(info["id"], mode=mode)
        mode_label = {"per_client": "每委托人一份", "per_case": "整案一份"}.get(mode, mode)
        flash(f"模板「{info['filename']}」上传成功，检测到 {len(placeholders)} 个占位符（生成模式：{mode_label}）", "success")
    except Exception as e:
        flash(f"模板上传成功，但解析占位符失败: {e}", "warning")

    return redirect(url_for("view_template", template_id=info["id"]))


@app.route("/templates/<template_id>/settings", methods=["POST"])
def update_template_settings_route(template_id):
    """更新模板的生成模式与适用当事人类型"""
    info = storage.get_template(template_id)
    if not info:
        flash("模板不存在", "danger")
        return redirect(url_for("list_templates"))

    mode = request.form.get("mode", "per_case")
    party_type = request.form.get("party_type", "all")
    storage.update_template_settings(template_id, mode=mode, party_type=party_type)
    flash("模板设置已更新", "success")
    return redirect(url_for("view_template", template_id=template_id))


@app.route("/templates/<template_id>")
def view_template(template_id):
    info = storage.get_template(template_id)
    if not info:
        flash("模板不存在", "danger")
        return redirect(url_for("list_templates"))

    # 重新解析占位符
    placeholders = []
    categorized = {"plaintiff": [], "defendant": [], "third_party": [], "general": []}
    try:
        result = template_engine.get_template_info(info["path"])
        placeholders = result["placeholders"]
        categorized = result["categorized"]
    except Exception:
        placeholders = info.get("placeholders", [])

    return render_template(
        "template_detail.html",
        template=info,
        placeholders=placeholders,
        categorized=categorized,
    )


@app.route("/templates/<template_id>/delete", methods=["POST"])
def delete_template_route(template_id):
    storage.delete_template(template_id)
    flash("模板已删除", "success")
    return redirect(url_for("list_templates"))


# ─── 案件管理 ─────────────────────────────────────────────────────

@app.route("/cases/new", methods=["GET"])
def new_case():
    templates = storage.list_templates()
    return render_template("case_new.html", templates=templates)


@app.route("/cases/new", methods=["POST"])
def create_case():
    data = request.form
    case = Case(
        name=data.get("name", ""),
        my_side=data.get("my_side", "原告"),
        cause_of_action=data.get("cause_of_action", ""),
        claim_amount=data.get("claim_amount", ""),
        procedure=data.get("procedure", ""),
        court=data.get("court", ""),
        case_number=data.get("case_number", ""),
        firm_name=data.get("firm_name", ""),
        firm_address=data.get("firm_address", ""),
        firm_phone=data.get("firm_phone", ""),
        lawyer1_name=data.get("lawyer1_name", ""),
        lawyer1_phone=data.get("lawyer1_phone", ""),
        lawyer1_title=data.get("lawyer1_title", "律师"),
        lawyer1_license_no=data.get("lawyer1_license_no", ""),
        lawyer1_wechat=data.get("lawyer1_wechat", ""),
        lawyer2_name=data.get("lawyer2_name", ""),
        lawyer2_phone=data.get("lawyer2_phone", ""),
        lawyer2_title=data.get("lawyer2_title", ""),
        lawyer2_license_no=data.get("lawyer2_license_no", ""),
        lawyer2_wechat=data.get("lawyer2_wechat", ""),
        fee_type=data.get("fee_type", "固定收费"),
        fee_lower=data.get("fee_lower", ""),
        fee_upper=data.get("fee_upper", ""),
        fee_notes=data.get("fee_notes", ""),
        contract_year=data.get("contract_year", ""),
        contract_seq=data.get("contract_seq", ""),
        sign_date=data.get("sign_date", ""),
        template_ids=request.form.getlist("template_ids"),
    )

    # 解析当事人 JSON
    parties_json = data.get("parties_json", "[]")
    try:
        party_list = json.loads(parties_json)
        for pdata in party_list:
            party = Party.from_dict(pdata)
            case.parties.append(party)
    except json.JSONDecodeError:
        pass

    # 自动生成案件名
    if not case.name:
        plaintiffs = case.get_parties_by_role(PartyRole.PLAINTIFF)
        defendants = case.get_parties_by_role(PartyRole.DEFENDANT)
        parts = []
        if plaintiffs:
            parts.append(plaintiffs[0].get_name())
        if case.cause_of_action:
            parts.append(f"诉{defendants[0].get_name() if defendants else ''}{case.cause_of_action}纠纷" if defendants else case.cause_of_action)
        case.name = "".join(parts) or "未命名案件"

    storage.save_case(case)
    flash(f"案件「{case.name}」创建成功", "success")
    return redirect(url_for("case_detail", case_id=case.id))


@app.route("/cases/<case_id>")
def case_detail(case_id):
    case = storage.get_case(case_id)
    if not case:
        flash("案件不存在", "danger")
        return redirect(url_for("index"))

    templates = storage.list_templates()
    output_files = storage.list_output_files()

    # 数据预览
    data_preview = {}
    try:
        data_preview = mapper.build_data_dict(case)
    except Exception:
        pass

    return render_template(
        "case_detail.html",
        case=case,
        templates=templates,
        data_preview=data_preview,
        output_files=output_files,
    )


@app.route("/cases/<case_id>/save", methods=["POST"])
def save_case(case_id):
    case = storage.get_case(case_id)
    if not case:
        flash("案件不存在", "danger")
        return redirect(url_for("index"))

    data = request.form

    # 更新字段
    case.name = data.get("name", case.name)
    case.my_side = data.get("my_side", case.my_side)
    case.cause_of_action = data.get("cause_of_action", case.cause_of_action)
    case.claim_amount = data.get("claim_amount", case.claim_amount)
    case.procedure = data.get("procedure", case.procedure)
    case.court = data.get("court", case.court)
    case.case_number = data.get("case_number", case.case_number)
    case.firm_name = data.get("firm_name", case.firm_name)
    case.firm_address = data.get("firm_address", case.firm_address)
    case.firm_phone = data.get("firm_phone", case.firm_phone)
    case.lawyer1_name = data.get("lawyer1_name", case.lawyer1_name)
    case.lawyer1_phone = data.get("lawyer1_phone", case.lawyer1_phone)
    case.lawyer1_title = data.get("lawyer1_title", case.lawyer1_title)
    case.lawyer1_license_no = data.get("lawyer1_license_no", case.lawyer1_license_no)
    case.lawyer1_wechat = data.get("lawyer1_wechat", case.lawyer1_wechat)
    case.lawyer2_name = data.get("lawyer2_name", case.lawyer2_name)
    case.lawyer2_phone = data.get("lawyer2_phone", case.lawyer2_phone)
    case.lawyer2_title = data.get("lawyer2_title", case.lawyer2_title)
    case.lawyer2_license_no = data.get("lawyer2_license_no", case.lawyer2_license_no)
    case.lawyer2_wechat = data.get("lawyer2_wechat", case.lawyer2_wechat)
    case.fee_type = data.get("fee_type", case.fee_type)
    case.fee_lower = data.get("fee_lower", case.fee_lower)
    case.fee_upper = data.get("fee_upper", case.fee_upper)
    case.fee_notes = data.get("fee_notes", case.fee_notes)
    case.contract_year = data.get("contract_year", case.contract_year)
    case.contract_seq = data.get("contract_seq", case.contract_seq)
    case.sign_date = data.get("sign_date", case.sign_date)
    case.template_ids = request.form.getlist("template_ids")

    # 更新当事人
    parties_json = data.get("parties_json", "[]")
    try:
        party_list = json.loads(parties_json)
        case.parties = []
        for pdata in party_list:
            party = Party.from_dict(pdata)
            case.parties.append(party)
    except json.JSONDecodeError:
        pass

    storage.save_case(case)
    flash("案件已保存", "success")
    return redirect(url_for("case_detail", case_id=case.id))


@app.route("/cases/<case_id>/delete", methods=["POST"])
def delete_case_route(case_id):
    storage.delete_case(case_id)
    flash("案件已删除", "success")
    return redirect(url_for("index"))


# ─── 智能数据预览 ─────────────────────────────────────────────────

@app.route("/cases/<case_id>/preview")
def preview_data(case_id):
    """返回智能映射后的数据预览（JSON）"""
    case = storage.get_case(case_id)
    if not case:
        return jsonify({"error": "案件不存在"}), 404

    try:
        data = mapper.build_data_dict(case)
        return jsonify(data)
    except Exception as e:
        return jsonify({"error": str(e)}), 500


# ─── 文档生成 ─────────────────────────────────────────────────────

@app.route("/cases/<case_id>/generate", methods=["POST"])
def generate_documents(case_id):
    case = storage.get_case(case_id)
    if not case:
        flash("案件不存在", "danger")
        return redirect(url_for("index"))

    # 优先使用页面提交的模板选择；如果没有，使用案件保存的默认模板
    template_ids = request.form.getlist("template_ids") or case.template_ids
    if not template_ids:
        flash("请先选择要使用的模板", "warning")
        return redirect(url_for("case_detail", case_id=case_id))

    generated = []
    errors = []

    for tid in template_ids:
        template_info = storage.get_template(tid)
        if not template_info:
            errors.append(f"模板 {tid} 不存在")
            continue

        template_path = template_info["path"]
        if not os.path.exists(template_path):
            errors.append(f"模板文件不存在: {template_info['filename']}")
            continue

        mode = template_info.get("mode", "per_case")
        party_type = template_info.get("party_type", "all")
        base, ext = os.path.splitext(template_info["filename"])

        if mode == "per_client":
            # 每委托人生成一份（授权委托书/送达地址确认书等）
            clients = case.get_my_parties()
            if not clients:
                errors.append(f"{template_info['filename']}: 案件没有我方当事人，无法生成")
                continue

            # 过滤适用当事人类型（自然人版/法人版送达确认书）
            matched = [c for c in clients
                       if party_type == "all"
                       or (party_type == "individual" and c.is_individual())
                       or (party_type == "company" and c.is_company())]
            if not matched:
                errors.append(f"{template_info['filename']}: 没有适用此模板的当事人（该模板适用于{ {'all':'全部','individual':'自然人','company':'公司/组织'}.get(party_type,'全部') }）")
                continue

            for client in matched:
                try:
                    data_dict = mapper.build_data_dict(case, client=client)
                    client_name = client.get_name() or "未命名当事人"
                    output_filename = f"{case.name}-{client_name}-{base}{ext}"
                    output_path = os.path.join(storage.OUTPUT_DIR, output_filename)
                    template_engine.fill_template(template_path, data_dict, output_path)
                    generated.append(output_filename)
                except Exception as e:
                    errors.append(f"{template_info['filename']}（{client.get_name() or ''}）: {e}")
        else:
            # 整案生成一份（委托合同等，甲方列表循环）
            try:
                data_dict = mapper.build_data_dict(case)
                output_filename = f"{case.name}-{base}{ext}"
                output_path = os.path.join(storage.OUTPUT_DIR, output_filename)
                template_engine.fill_template(template_path, data_dict, output_path)
                generated.append(output_filename)
            except Exception as e:
                errors.append(f"{template_info['filename']}: {e}")

    if generated:
        flash(f"成功生成 {len(generated)} 个文书：{', '.join(generated)}", "success")
    if errors:
        flash(f"生成失败的文书：{'；'.join(errors)}", "danger")

    return redirect(url_for("case_detail", case_id=case_id))


# ─── 文件预览 ─────────────────────────────────────────────────────

@app.route("/preview-docx/<filename>")
def preview_docx(filename):
    """将已生成的 docx 转为简单 HTML 供浏览器预览"""
    import docx
    import html

    # 基础路径安全检查
    if not filename or "/" in filename or "\\" in filename or filename.startswith("."):
        return "无效文件名", 400

    file_path = os.path.join(storage.OUTPUT_DIR, filename)
    if not os.path.exists(file_path) or not filename.lower().endswith(".docx"):
        return "文件不存在", 404

    try:
        document = docx.Document(file_path)
    except Exception as e:
        return f"无法读取文件: {e}", 500

    parts = []
    parts.append("""
    <style>
        .docx-preview { font-family: 'Noto Serif SC', 'Songti SC', 'SimSun', serif; line-height: 1.8; color: #333; max-width: 800px; margin: 0 auto; padding: 20px; }
        .docx-preview h1, .docx-preview h2, .docx-preview h3 { text-align: center; margin: 1em 0; }
        .docx-preview p { text-indent: 2em; margin: 0.6em 0; text-align: justify; }
        .docx-preview p.no-indent { text-indent: 0; }
        .docx-preview table { width: 100%; border-collapse: collapse; margin: 1em 0; }
        .docx-preview table td, .docx-preview table th { border: 1px solid #ccc; padding: 8px; }
        .docx-preview .center { text-align: center; }
        .docx-preview .right { text-align: right; }
        .docx-preview .preview-note { color: #888; font-size: 0.85em; text-align: center; margin-bottom: 2em; border-bottom: 1px solid #eee; padding-bottom: 1em; }
    </style>
    <div class="docx-preview">
    <div class="preview-note">在线预览（段落/表格），复杂格式以实际下载文件为准</div>
    """)

    for para in document.paragraphs:
        text = para.text.strip()
        if not text:
            parts.append("<br>")
            continue
        escaped = html.escape(text)
        # 简单判断：居中对齐、右对齐
        alignment = para.alignment
        cls = ""
        if alignment == 1:
            cls = "center"
        elif alignment == 2:
            cls = "right"
        # 标题粗测：长度短且无标点的居中作为标题
        style_name = para.style.name if para.style else ""
        if (style_name and style_name.startswith("Heading")) or (alignment == 1 and len(text) < 50 and not text.endswith(("，", "。", "；", "、"))):
            parts.append(f"<h3 class=\"{cls}\">{escaped}</h3>")
        else:
            parts.append(f"<p class=\"{cls}\">{escaped}</p>")

    for table in document.tables:
        parts.append("<table>")
        for row in table.rows:
            parts.append("<tr>")
            for cell in row.cells:
                # 合并单元格内的段落
                cell_text = "<br>".join(html.escape(p.text) for p in cell.paragraphs)
                parts.append(f"<td>{cell_text}</td>")
            parts.append("</tr>")
        parts.append("</table>")

    parts.append("</div>")
    return "".join(parts)


# ─── 文件下载 ─────────────────────────────────────────────────────

@app.route("/download/<filename>")
def download_file(filename):
    return send_from_directory(
        storage.OUTPUT_DIR,
        filename,
        as_attachment=True,
    )


@app.route("/output-files")
def list_output_files():
    files = storage.list_output_files()
    return jsonify(files)


# ─── 启动 ─────────────────────────────────────────────────────────

if __name__ == "__main__":
    os.makedirs(storage.TEMPLATES_DIR, exist_ok=True)
    os.makedirs(storage.OUTPUT_DIR, exist_ok=True)
    print("=" * 60)
    print("  一键生成文书 — 律师委托材料自动填写系统")
    print("=" * 60)
    print(f"  打开浏览器访问: http://127.0.0.1:5005")
    print(f"  模板目录: {storage.TEMPLATES_DIR}")
    print(f"  输出目录: {storage.OUTPUT_DIR}")
    print("=" * 60)
    app.run(debug=True, host="127.0.0.1", port=5005)
