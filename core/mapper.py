"""
智能变量映射器。

核心职责：将结构化案件数据（Case 对象）映射为模板填充用的扁平字典。
根据占位符的命名约定自动匹配合适的数据。

变量体系分三类：
1. 视角变量（核心，匹配用户真实模板）：
   - {{委托人名称}} {{委托人地址}} {{委托人身份证号}} → 我方当事人（自然人或公司）
   - {{受托人1姓名}} {{受托人1电话}} {{受托人1职务}} → 承办律师1
   - {{受托人2姓名}} ... → 承办律师2（可留空）
   - {{对方当事人}} → 相对方名称
   - {{甲方列表}} → 循环列表（合同模板多个甲方用，元素含 名称/证件号/地址/联系方式）
2. 角色前缀变量（兼容）：
   - {{原告名称}} {{被告法定代表人}} {{第三人地址}} → 对应角色当事人
   - 支持序号：{{原告2名称}}
3. 通用变量：
   - {{案由}} {{标的额}} {{代理程序}} {{法院}} {{案号}} {{承办律师}} ...
"""

import re
from typing import Optional

from .models import Case, Party, PartyRole, PartyType


# ─── 视角变量（委托人/受托人/对方） ──────────────────────────────

def _client_party(case: Case, client: Optional[Party] = None) -> Optional[Party]:
    """我方当事人（委托人/甲方）"""
    if client is not None:
        return client
    parties = case.get_my_parties()
    return parties[0] if parties else None


def resolve_client_field(case: Case, field_name: str, client: Optional[Party] = None) -> str:
    """解析委托人相关字段（视角变量）"""
    party = _client_party(case, client)
    if party is None:
        return ""

    # 委托人专属字段
    client_map = {
        '名称': lambda p: p.get_name(),
        '姓名': lambda p: p.get_name(),
        '地址': lambda p: p.get_address(),
        '住址': lambda p: p.get_address(),
        '身份证号': lambda p: p.individual.id_number if p.is_individual() else "",
        '身份证号码': lambda p: p.individual.id_number if p.is_individual() else "",
        '电话': lambda p: p.get_phone(),
        '联系电话': lambda p: p.get_phone(),
        '微信': lambda p: p.individual.phone if p.is_individual() else p.company.phone,
        '微信号': lambda p: p.individual.phone if p.is_individual() else p.company.phone,
        '法定代表人': lambda p: p.company.legal_rep_name if p.is_company() else "",
        '法定代表人姓名': lambda p: p.company.legal_rep_name if p.is_company() else "",
        '法定代表人职务': lambda p: p.company.legal_rep_title if p.is_company() else "",
        '法定代表人身份证号': lambda p: p.company.legal_rep_id if p.is_company() else "",
        '信用代码': lambda p: p.company.credit_code if p.is_company() else "",
        '统一社会信用代码': lambda p: p.company.credit_code if p.is_company() else "",
        '公司全称': lambda p: p.company.company_name if p.is_company() else "",
        '邮编': lambda p: p.individual.zip_code if p.is_individual() else p.company.zip_code,
    }
    cleaned = field_name.replace('的', '').strip()
    if cleaned in client_map:
        return client_map[cleaned](party)
    return f"【未匹配: {field_name}】"


def _party_info_dict(party: Party) -> dict:
    """生成甲方循环块用的数据字典"""
    if party.is_individual():
        return {
            '名称': party.individual.name,
            '证件号': party.individual.id_number,
            '地址': party.individual.address,
            '联系方式': party.individual.phone,
        }
    return {
        '名称': party.company.company_name,
        '证件号': party.company.credit_code,
        '地址': party.company.registered_address or party.company.office_address,
        '联系方式': party.company.phone,
    }


# ─── 角色前缀变量（原告/被告/第三人） ────────────────────────────

PARTY_FIELD_MAP: dict[str, tuple] = {
    '名称':             (lambda p: p.get_name(), lambda p: p.get_name(), lambda p: p.get_name()),
    '姓名':             (lambda p: p.get_name(), lambda p: p.get_name(), lambda p: p.get_name()),
    '地址':             (lambda p: p.get_address(), lambda p: p.individual.address, lambda p: p.company.registered_address or p.company.office_address),
    '住址':             (lambda p: p.get_address(), lambda p: p.individual.address, lambda p: p.company.registered_address or p.company.office_address),
    '电话':             (lambda p: p.get_phone(), lambda p: p.individual.phone, lambda p: p.company.phone),
    '联系电话':         (lambda p: p.get_phone(), lambda p: p.individual.phone, lambda p: p.company.phone),
    '邮编':             (None, lambda p: p.individual.zip_code, lambda p: p.company.zip_code),
    '性别':             (None, lambda p: p.individual.gender, None),
    '身份证号':         (None, lambda p: p.individual.id_number, None),
    '身份证号码':       (None, lambda p: p.individual.id_number, None),
    '出生日期':         (None, lambda p: p.individual.dob, None),
    '民族':             (None, lambda p: p.individual.ethnicity, None),
    '公司全称':         (None, None, lambda p: p.company.company_name),
    '统一社会信用代码': (None, None, lambda p: p.company.credit_code),
    '信用代码':         (None, None, lambda p: p.company.credit_code),
    '法定代表人':       (None, None, lambda p: p.company.legal_rep_name),
    '法定代表人姓名':   (None, None, lambda p: p.company.legal_rep_name),
    '法定代表人身份证号': (None, None, lambda p: p.company.legal_rep_id),
    '法人身份证号':     (None, None, lambda p: p.company.legal_rep_id),
    '法定代表人职务':   (None, None, lambda p: p.company.legal_rep_title),
    '法人职务':         (None, None, lambda p: p.company.legal_rep_title),
    '注册地址':         (None, None, lambda p: p.company.registered_address),
    '办公地址':         (None, None, lambda p: p.company.office_address),
}


def resolve_party_field(party: Party, field_name: str) -> str:
    """解析角色前缀变量中的字段"""
    funcs = PARTY_FIELD_MAP.get(field_name)
    if funcs is None:
        cleaned = field_name.replace('的', '').strip()
        funcs = PARTY_FIELD_MAP.get(cleaned)
    if funcs is None:
        if field_name in ('当事人', '对方当事人', '相对方'):
            return party.get_name()
        return f"【未匹配: {field_name}】"

    general_fn, individual_fn, company_fn = funcs
    fn = individual_fn or general_fn if party.is_individual() else company_fn or general_fn
    if fn is None:
        return ""
    return fn(party)


def _has_role_prefix(placeholder: str) -> tuple[Optional[PartyRole], str, int]:
    """检测原告/被告/第三人前缀，返回 (角色, 字段名, 序号)"""
    m = re.match(r'^(原告|被告|第三人)(\d*)(.*)$', placeholder)
    if m:
        role_str, idx_str, field = m.group(1), m.group(2), m.group(3)
        role_map = {'原告': PartyRole.PLAINTIFF, '被告': PartyRole.DEFENDANT, '第三人': PartyRole.THIRD_PARTY}
        idx = int(idx_str) if idx_str else 1
        return role_map.get(role_str), field.strip(), idx
    return None, placeholder, 1


# ─── 通用字段映射（案件/律师/费用） ──────────────────────────────

def resolve_general_field(placeholder: str, case: Case) -> str:
    """解析无角色前缀的通用字段"""
    field_map = {
        '案由': lambda: case.cause_of_action,
        '标的': lambda: case.claim_amount,
        '标的额': lambda: case.claim_amount,
        '诉讼标的': lambda: case.claim_amount,
        '代理程序': lambda: case.procedure,
        '代理阶段': lambda: case.procedure,
        '法院': lambda: case.court,
        '仲裁委': lambda: case.court,
        '案号': lambda: case.case_number,
        '案件编号': lambda: case.case_number,
        '案件名称': lambda: case.name or "",
        '律所名称': lambda: case.firm_name,
        '律师事务所': lambda: case.firm_name,
        '律所地址': lambda: case.firm_address,
        '律师事务所地址': lambda: case.firm_address,
        '律所电话': lambda: case.firm_phone,
        '乙方名称': lambda: case.firm_name,
        '承办律师': lambda: case.lawyer1_name,
        '承办律师1': lambda: case.lawyer1_name,
        '律师1': lambda: case.lawyer1_name,
        '律师1姓名': lambda: case.lawyer1_name,
        '律师1电话': lambda: case.lawyer1_phone,
        '律师1职务': lambda: case.lawyer1_title,
        '律师执业证号': lambda: case.lawyer1_license_no,
        '承办律师电话': lambda: case.lawyer1_phone,
        '承办律师微信': lambda: case.lawyer1_wechat,
        '承办律师执业证号': lambda: case.lawyer1_license_no,
        '承办律师2': lambda: case.lawyer2_name,
        '律师2': lambda: case.lawyer2_name,
        '律师2姓名': lambda: case.lawyer2_name,
        '律师2电话': lambda: case.lawyer2_phone,
        '律师2职务': lambda: case.lawyer2_title,
        '律师2执业证号': lambda: case.lawyer2_license_no,
        '律师2微信': lambda: case.lawyer2_wechat,
        '律师姓名': lambda: case.lawyer1_name,
        '律师电话': lambda: case.lawyer1_phone,
        '收费方式': lambda: case.fee_type,
        '律师费': lambda: case.fee_lower,
        '律师费小写': lambda: case.fee_lower,
        '律师费大写': lambda: case.fee_upper,
        '前期律师费': lambda: case.fee_lower,
        '前期律师费小写': lambda: case.fee_lower,
        '前期律师费大写': lambda: case.fee_upper,
        '后期律师费说明': lambda: case.fee_notes,
        '律师费说明': lambda: case.fee_notes,
        '合同编号年份': lambda: case.contract_year,
        '合同编号序号': lambda: case.contract_seq,
        '签约日期': lambda: case.sign_date,
        '签约时间': lambda: case.sign_date,
        '签署日期': lambda: case.sign_date,
        '出具日期': lambda: case.sign_date,
        '日期': lambda: case.sign_date,
        '对方当事人': lambda: _opposite_names(case),
        '相对方': lambda: _opposite_names(case),
    }

    # 委托人/受托人 视角字段
    if placeholder in ('委托人名称', '委托人姓名', '委托人地址', '委托人住址', '委托人身份证号',
                       '委托人身份证号码', '委托人电话', '委托人联系电话', '委托人微信', '委托人微信号',
                       '委托人法定代表人', '委托人法定代表人姓名', '委托人法定代表人职务',
                       '委托人法定代表人身份证号', '委托人信用代码', '委托人统一社会信用代码',
                       '委托人公司全称', '委托人邮编'):
        field = placeholder.replace('委托人', '')
        return resolve_client_field(case, field)
    if placeholder in ('受托人1姓名', '受托人1电话', '受托人1职务', '受托人1执业证号', '受托人1微信'):
        field = placeholder.replace('受托人1', '')
        return _trustee_field(case, 1, field)
    if placeholder in ('受托人2姓名', '受托人2电话', '受托人2职务', '受托人2执业证号', '受托人2微信'):
        field = placeholder.replace('受托人2', '')
        return _trustee_field(case, 2, field)
    if placeholder.startswith('委托人') and placeholder not in ('委托人',):
        return resolve_client_field(case, placeholder[len('委托人'):])
    if placeholder in ('委托人',):
        return _client_names(case)

    if placeholder in field_map:
        return field_map[placeholder]()
    return f"【未匹配: {placeholder}】"


def _trustee_field(case: Case, idx: int, field: str) -> str:
    """受托人字段"""
    if idx == 1:
        name, phone, title, lic, wx = case.lawyer1_name, case.lawyer1_phone, case.lawyer1_title, case.lawyer1_license_no, case.lawyer1_wechat
    else:
        name, phone, title, lic, wx = case.lawyer2_name, case.lawyer2_phone, case.lawyer2_title, case.lawyer2_license_no, case.lawyer2_wechat

    mapping = {
        '姓名': name, '电话': phone, '联系电话': phone, '职务': title,
        '执业证号': lic, '微信': wx,
    }
    cleaned = field.replace('的', '').strip()
    return mapping.get(cleaned, f"【未匹配: {field}】")


def _client_names(case: Case) -> str:
    """全部我方当事人名称合并"""
    names = [p.get_name() for p in case.get_my_parties() if p.get_name()]
    return "、".join(names) if names else ""


def _opposite_names(case: Case) -> str:
    """全部对方当事人名称合并"""
    names = [p.get_name() for p in case.get_opposite_parties() if p.get_name()]
    return "、".join(names) if names else ""


# ─── 主入口 ───────────────────────────────────────────────────────

def build_data_dict(case: Case, client: Optional[Party] = None) -> dict:
    """
    根据 Case 数据构建完整的扁平 {占位符: 值} 字典。

    Args:
        case: 案件数据
        client: 指定单个委托人（生成委托书/送达确认书等按人分份的文书时传入），
                为 None 时使用第一个我方当事人或合并写法。
    """
    data = {}

    # 1. 通用字段
    general_keys = [
        '案由', '标的额', '代理程序', '法院', '案号', '案件名称',
        '律所名称', '律所地址', '律所电话', '乙方名称',
        '承办律师', '承办律师电话', '承办律师微信', '律师执业证号',
        '律师1电话', '律师1职务', '律师1微信', '律师1执业证号',
        '律师2', '律师2电话', '律师2职务', '律师2微信', '律师2执业证号',
        '收费方式', '律师费小写', '律师费大写',
        '前期律师费小写', '前期律师费大写', '后期律师费说明',
        '签约日期', '签署日期', '出具日期',
        '对方当事人', '相对方',
    ]
    for key in general_keys:
        val = resolve_general_field(key, case)
        if val and not val.startswith('【未匹配'):
            data[key] = val

    # 2. 委托人视角字段（单委托人）
    client_fields = [
        '委托人名称', '委托人姓名', '委托人地址', '委托人住址', '委托人身份证号',
        '委托人电话', '委托人微信', '委托人法定代表人', '委托人法定代表人姓名',
        '委托人法定代表人职务', '委托人法定代表人身份证号', '委托人信用代码', '委托人邮编',
        '受托人1姓名', '受托人1电话', '受托人1职务', '受托人1执业证号', '受托人1微信',
        '受托人2姓名', '受托人2电话', '受托人2职务', '受托人2执业证号', '受托人2微信',
        '委托人', '代理权限', '代理权限选项',
        # 法定代表人身份证明书 变量
        '公司全称', '法人姓名', '法人身份证号', '法人职务', '证明书出具日期',
    ]
    for key in client_fields:
        if key in ('委托人',):
            data[key] = _client_names(case) if client is None else (client.get_name() if client else "")
            continue
        if key in ('代理权限', '代理权限选项'):
            data[key] = '特别授权' if key == '代理权限' else '贰'
            continue
        if key == '证明书出具日期':
            data[key] = case.sign_date
            continue
        if key == '公司全称':
            data[key] = resolve_client_field(case, '公司全称', client)
            continue
        if key in ('法人姓名', '法人身份证号', '法人职务'):
            field = {'法人姓名': '法定代表人', '法人身份证号': '法定代表人身份证号', '法人职务': '法定代表人职务'}[key]
            data[key] = resolve_client_field(case, field, client)
            continue
        if key.startswith('委托人'):
            val = resolve_client_field(case, key[len('委托人'):], client)
        else:  # 受托人
            val = resolve_general_field(key, case)
        if val and not val.startswith('【未匹配') and not val.startswith('【'):
            data[key] = val

    # 3. 甲方循环列表（合同多甲方）
    data['甲方列表'] = [_party_info_dict(p) for p in case.get_my_parties()]

    # 4. 角色前缀变量（兼容原告/被告/第三人）
    for party in case.parties:
        role_prefix = party.role.value
        idx = party.index
        role_keys = [role_prefix]
        if idx > 1:
            role_keys.append(f"{role_prefix}{idx}")
        fields_to_try = [
            '名称', '姓名', '地址', '住址', '电话', '联系电话', '邮编',
            '性别', '身份证号', '身份证号码', '出生日期', '民族',
            '公司全称', '统一社会信用代码', '信用代码',
            '法定代表人', '法定代表人姓名', '法定代表人身份证号', '法定代表人职务',
            '注册地址', '办公地址',
        ]
        for rolename in role_keys:
            for field in fields_to_try:
                key = f"{rolename}{field}"
                val = resolve_party_field(party, field)
                if val and not val.startswith('【'):
                    data[key] = val

    # 5. 派生字段
    _add_compound_fields(case, data, client)

    return data


def _add_compound_fields(case: Case, data: dict, client: Optional[Party]):
    """添加派生/复合字段"""
    client_party = _client_party(case, client)
    if client_party is not None and client_party.get_name():
        data['甲方名称'] = client_party.get_name()

    if not data.get('案件名称'):
        plaintiffs = case.get_parties_by_role(PartyRole.PLAINTIFF)
        defendants = case.get_parties_by_role(PartyRole.DEFENDANT)
        parts = []
        if plaintiffs and plaintiffs[0].get_name():
            parts.append(plaintiffs[0].get_name())
        if case.cause_of_action:
            def_name = defendants[0].get_name() if defendants else ''
            parts.append(f"诉{def_name}{case.cause_of_action}纠纷" if def_name else case.cause_of_action)
        name = "".join(parts) or "未命名案件"
        data['案件名称'] = name
