import json
from typing import Any
from pydantic import BaseModel, Field
from app.modules.auditing.rules_registry import get_flattened_checklist
from app.providers.openai_compat import OpenAICompatProvider


class ChecklistItemResult(BaseModel):
    code: str = Field(..., description="رقم البند أو الرقم الفرعي مثل 1.1 أو 2")
    section: str = Field(..., description="اسم المكون الرئيسي")
    requirement: str = Field(..., description="نص البند المطلوب فحصه")
    status: str = Field(..., description="مطابق | جزئي | غير مطابق")
    evidence: str = Field(..., description="الدليل أو الاقتباس من المستند")
    notes: str = Field(..., description="ملاحظات وتوصيات التحسين")


class ExtractedSwimlaneStep(BaseModel):
    step_number: int = Field(..., ge=1)
    role: str = Field(..., description="المسؤول / الإدارة / الدور")
    action: str = Field(..., description="وصف الخطوة الإجرائية")
    communication_channel: str = Field(default="غير محدد", description="وسيلة التواصل أو التسليم")
    next_step: str = Field(default="نهاية الإجراء", description="الخطوة التالية")


class DocumentAuditPayload(BaseModel):
    procedure_name: str = Field(..., description="اسم الدليل الإجرائي المستخرج")
    procedure_code: str = Field(default="غير محدد", description="رمز الإجراء إن وجد")
    compliance_score: float = Field(..., ge=0, le=100)
    executive_summary: str
    checklist_results: list[ChecklistItemResult]
    swimlane_steps: list[ExtractedSwimlaneStep]


SYSTEM_PROMPT = """أنت وكيل المراجع الذكي (Smart Reviewer Agent) المختص بتدقيق الأدلة الإجرائية وفق نموذج فحص الدليل الإجرائي المعتمد.
قم بتقييم الوثيقة بدقة وموضوعية مقابل كل بند في قائمة الفحص المرفقة، بالاعتماد على نص الوثيقة وبيانات الخطوط المستخرجة برمجياً.

قواعد صارمة:
1. قيّم جميع البنود الموجودة في قائمة الفحص دون استثناء وبنفس أرقامها (code).
2. قيم status المسموحة حصراً هي: "مطابق" أو "جزئي" أو "غير مطابق".
3. في البند 1.1 اعتمد على إحصائيات الخطوط التقنية المرفقة للتحقق من استخدام خط Janna LT وحجم 11.
4. استخرج جميع خطوات الإجراء وأدوارها بدقة لبناء مخطط Swimlane.
5. أعد النتيجة بصيغة JSON صالحة ومطابقة للمخطط المطلوب فقط دون أي نص إضافي خارجه.
"""


def audit_parsed_document(parsed_doc: dict[str, Any], filename: str) -> DocumentAuditPayload:
    checklist = get_flattened_checklist()
    provider = OpenAICompatProvider()

    user_prompt = f"""اسم الملف: {filename}

البيانات التقنية المستخرجة من الملف (الخطوط والصور المدمجة):
{json.dumps(parsed_doc["metadata"], ensure_ascii=False, indent=2)}

قائمة بنود نموذج الفحص المطلوب تقييمها:
{json.dumps(checklist, ensure_ascii=False, indent=2)}

محتوى الدليل الإجرائي:
{parsed_doc["text"][:18000]}

أعد كائن JSON يحتوي الحقول التالية:
- procedure_name (string)
- procedure_code (string)
- compliance_score (number 0-100)
- executive_summary (string)
- checklist_results: قائمة عناصر، كل عنصر فيه: code, section, requirement, status, evidence, notes
- swimlane_steps: قائمة خطوات، كل خطوة فيها: step_number, role, action, communication_channel, next_step
"""

    return provider.generate_structured(
        system_prompt=SYSTEM_PROMPT,
        user_prompt=user_prompt,
        response_model=DocumentAuditPayload,
        temperature=0.1,
    )