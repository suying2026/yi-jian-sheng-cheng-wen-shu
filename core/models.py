"""数据模型：当事人、案件、当事人信息"""

from dataclasses import dataclass, field, asdict
from typing import Optional
from enum import Enum


class PartyType(Enum):
    INDIVIDUAL = "自然人"
    COMPANY = "公司/组织"

    def __str__(self):
        return self.value


class PartyRole(Enum):
    PLAINTIFF = "原告"
    DEFENDANT = "被告"
    THIRD_PARTY = "第三人"

    def __str__(self):
        return self.value


@dataclass
class IndividualInfo:
    """自然人信息"""
    name: str = ""
    gender: str = ""
    id_number: str = ""
    dob: str = ""  # 出生日期
    ethnicity: str = ""
    address: str = ""
    phone: str = ""
    zip_code: str = ""


@dataclass
class CompanyInfo:
    """公司/组织信息"""
    company_name: str = ""
    credit_code: str = ""  # 统一社会信用代码
    legal_rep_name: str = ""
    legal_rep_id: str = ""
    legal_rep_title: str = ""  # 职务，默认"法定代表人"
    registered_address: str = ""
    office_address: str = ""  # 实际办公地址
    phone: str = ""
    zip_code: str = ""


@dataclass
class Party:
    """当事人：包含角色、类型和对应的详细信息"""
    role: PartyRole = PartyRole.PLAINTIFF
    type: PartyType = PartyType.INDIVIDUAL
    index: int = 1
    individual: IndividualInfo = field(default_factory=IndividualInfo)
    company: CompanyInfo = field(default_factory=CompanyInfo)

    def is_individual(self) -> bool:
        return self.type == PartyType.INDIVIDUAL

    def is_company(self) -> bool:
        return self.type == PartyType.COMPANY

    def get_name(self) -> str:
        if self.is_individual():
            return self.individual.name
        return self.company.company_name

    def get_address(self) -> str:
        if self.is_individual():
            return self.individual.address
        return self.company.registered_address or self.company.office_address

    def get_phone(self) -> str:
        if self.is_individual():
            return self.individual.phone
        return self.company.phone

    def to_dict(self) -> dict:
        d = {
            "role": self.role.value,
            "type": self.type.value,
            "index": self.index,
        }
        if self.is_individual():
            d.update(asdict(self.individual))
        else:
            d.update(asdict(self.company))
        return d

    @classmethod
    def from_dict(cls, data: dict) -> "Party":
        role = PartyRole.PLAINTIFF
        for r in PartyRole:
            if r.value == data.get("role"):
                role = r
                break
        ptype = PartyType.INDIVIDUAL
        for t in PartyType:
            if t.value == data.get("type"):
                ptype = t
                break

        party = cls(role=role, type=ptype, index=data.get("index", 1))
        if ptype == PartyType.INDIVIDUAL:
            party.individual = IndividualInfo(
                name=data.get("name", ""),
                gender=data.get("gender", ""),
                id_number=data.get("id_number", ""),
                dob=data.get("dob", ""),
                ethnicity=data.get("ethnicity", ""),
                address=data.get("address", ""),
                phone=data.get("phone", ""),
                zip_code=data.get("zip_code", ""),
            )
        else:
            party.company = CompanyInfo(
                company_name=data.get("company_name", "") or data.get("name", ""),
                credit_code=data.get("credit_code", ""),
                legal_rep_name=data.get("legal_rep_name", ""),
                legal_rep_id=data.get("legal_rep_id", ""),
                legal_rep_title=data.get("legal_rep_title", "法定代表人"),
                registered_address=data.get("registered_address", "") or data.get("address", ""),
                office_address=data.get("office_address", ""),
                phone=data.get("phone", ""),
                zip_code=data.get("zip_code", ""),
            )
        return party


@dataclass
class Case:
    """完整案件数据结构"""
    id: str = ""
    name: str = ""  # 案件名称，如"张三诉李四买卖合同纠纷"
    parties: list[Party] = field(default_factory=list)

    # 我方代理方：原告 / 被告 / 双方
    # 决定"委托人/甲方"等视角变量映射到哪些当事人
    my_side: str = "原告"

    # 案件信息
    cause_of_action: str = ""  # 案由
    claim_amount: str = ""  # 标的额（数字字符串）
    procedure: str = ""  # 代理程序：一审/二审/执行/仲裁
    court: str = ""  # 法院/仲裁委名称
    case_number: str = ""  # 案号

    # 律师信息
    firm_name: str = ""
    firm_address: str = ""
    firm_phone: str = ""
    lawyer1_name: str = ""
    lawyer1_phone: str = ""
    lawyer1_title: str = "律师"
    lawyer1_license_no: str = ""  # 律师执业证号
    lawyer1_wechat: str = ""
    lawyer2_name: str = ""
    lawyer2_phone: str = ""
    lawyer2_title: str = ""
    lawyer2_license_no: str = ""
    lawyer2_wechat: str = ""

    # 收费信息
    fee_type: str = "固定收费"  # 固定收费/风险收费
    fee_lower: str = ""  # 小写
    fee_upper: str = ""  # 大写
    fee_notes: str = ""  # 风险收费说明
    contract_year: str = ""
    contract_seq: str = ""
    sign_date: str = ""  # 签约日期

    # 关联模板
    template_ids: list[str] = field(default_factory=list)

    created_at: str = ""

    def get_parties_by_role(self, role: PartyRole) -> list[Party]:
        return [p for p in self.parties if p.role == role]

    def get_first_party(self, role: PartyRole) -> Optional[Party]:
        parties = self.get_parties_by_role(role)
        return parties[0] if parties else None

    def get_my_parties(self) -> list[Party]:
        """我方当事人（委托人/甲方）"""
        if self.my_side == "被告":
            return self.get_parties_by_role(PartyRole.DEFENDANT)
        if self.my_side == "双方":
            return self.parties
        return self.get_parties_by_role(PartyRole.PLAINTIFF)

    def get_opposite_parties(self) -> list[Party]:
        """对方当事人（相对方）"""
        if self.my_side == "被告":
            return self.get_parties_by_role(PartyRole.PLAINTIFF)
        if self.my_side == "双方":
            return []
        return self.get_parties_by_role(PartyRole.DEFENDANT)

    def to_dict(self) -> dict:
        return {
            "id": self.id,
            "name": self.name,
            "parties": [p.to_dict() for p in self.parties],
            "my_side": self.my_side,
            "cause_of_action": self.cause_of_action,
            "claim_amount": self.claim_amount,
            "procedure": self.procedure,
            "court": self.court,
            "case_number": self.case_number,
            "firm_name": self.firm_name,
            "firm_address": self.firm_address,
            "firm_phone": self.firm_phone,
            "lawyer1_name": self.lawyer1_name,
            "lawyer1_phone": self.lawyer1_phone,
            "lawyer1_title": self.lawyer1_title,
            "lawyer1_license_no": self.lawyer1_license_no,
            "lawyer1_wechat": self.lawyer1_wechat,
            "lawyer2_name": self.lawyer2_name,
            "lawyer2_phone": self.lawyer2_phone,
            "lawyer2_title": self.lawyer2_title,
            "lawyer2_license_no": self.lawyer2_license_no,
            "lawyer2_wechat": self.lawyer2_wechat,
            "fee_type": self.fee_type,
            "fee_lower": self.fee_lower,
            "fee_upper": self.fee_upper,
            "fee_notes": self.fee_notes,
            "contract_year": self.contract_year,
            "contract_seq": self.contract_seq,
            "sign_date": self.sign_date,
            "template_ids": self.template_ids,
            "created_at": self.created_at,
        }

    @classmethod
    def from_dict(cls, data: dict) -> "Case":
        case = cls(
            id=data.get("id", ""),
            name=data.get("name", ""),
            parties=[Party.from_dict(p) for p in data.get("parties", [])],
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
            template_ids=data.get("template_ids", []),
            created_at=data.get("created_at", ""),
        )
        return case
