"""智能体推理引擎：流程调度、基于不确定性的决策、结构化报告生成。"""
import json
from pathlib import Path
from typing import Any, Dict, List, Optional, Tuple
import numpy as np
import cv2

try:
    import torch
    import torch.nn.functional as F
except ImportError:
    torch = None
    F = None

from ..data.preprocess import preprocess_image_for_classification, preprocess_image_for_segmentation
from ..config import (
    CLASS_NAMES,
    IMG_SIZE,
    SEG_SIZE,
    NORM_MEAN,
    NORM_STD,
    IFLYTEK_APP_ID,
    IFLYTEK_API_KEY,
    IFLYTEK_API_SECRET,
    IFLYTEK_API_PASSWORD,
    SPARK_HTTP_BASE_URL,
    SPARK_HTTP_MODEL,
    IFLYTEK_SPARK_WS_PATH,
    IFLYTEK_SPARK_DOMAIN,
    SPARK_HOST,
)

# 七类皮肤病变的通俗名称与一句话说明（方便非医学背景用户理解）
LAYMAN_CLASS = {
    "akiec": ("光化性角化病/鳞状细胞癌早期", "多为日晒引起的皮肤角化，部分可能进展，需医生确认。"),
    "bcc": ("基底细胞癌", "常见皮肤癌，多生长缓慢，早发现可治愈，建议尽快就诊。"),
    "bkl": ("良性角化病", "良性病变，通常无需紧急处理，可定期观察。"),
    "df": ("皮肤纤维瘤", "良性小疙瘩，一般无需治疗。"),
    "mel": ("黑色素瘤", "恶性程度较高，需尽快到医院做进一步检查。"),
    "nv": ("色素痣", "多为良性痣，多数无需处理；若有变大、变色、破溃应就医。"),
    "vasc": ("血管类病变", "如血管瘤等，多为良性，必要时可请医生评估。"),
}

# 每类结果的详细说明（便于用户理解并支持后续向医生提问）
LAYMAN_DETAIL = {
    "akiec": "多与长期日晒有关，表现为粗糙、角化的小斑片；部分可能进展，需医生判断是否需治疗或活检。",
    "bcc": "最常见的皮肤癌类型，生长较慢、转移少，早期治疗预后好；医生会根据大小和部位决定手术或其它治疗。",
    "bkl": "良性病变，外观可能与恶性病变相似，需医生鉴别；通常观察即可，必要时可做皮肤镜或活检排除恶性。",
    "df": "良性小硬结，常为褐色，多无需处理；若影响外观或反复摩擦可考虑切除。",
    "mel": "恶性程度较高，早发现、早治疗非常关键；医生会安排进一步检查（如活检）并制定治疗方案。",
    "nv": "即俗称的「痣」，多数为良性，不影响健康；需留意是否不对称、边界不清、颜色不均、变大或破溃，出现这些情况应就医。",
    "vasc": "与血管相关的良性病变，如血管瘤；多数可观察，若影响外观或部位特殊可请医生评估是否需处理。",
}

# 每类结果下，用户可向医生咨询的示例问题（支持用户继续提问）
LAYMAN_FOLLOWUP = {
    "akiec": "是否需要做活检或切除？如何防晒与复查？",
    "bcc": "建议采用哪种治疗方式？术后如何复查？",
    "bkl": "是否需要做皮肤镜或活检？多久复查一次？",
    "df": "是否需要切除？不处理会有什么影响？",
    "mel": "下一步需要做哪些检查？治疗方案有哪些？",
    "nv": "是否需要切除或做皮肤镜？如何自我观察、多久复查？",
    "vasc": "是否需要治疗？会否自行消退或增大？",
}

# 通俗说明中「图片检测」的解释（给非医学用户看）
LAYMAN_WHAT_IS_DETECTION = (
    "【什么是图片检测】系统会根据您上传的皮肤照片，用人工智能分析图像中的特征，"
    "给出一个可能的结果参考。这只是对「这张照片」的自动分析结论，不能替代医院诊断。"
)


def _build_layman_report(report: Dict[str, Any]) -> Tuple[str, str, str]:
    """根据报告生成通俗描述与建议，供非医学用户阅读；内容较详细，并支持用户携带结果向医生继续提问。返回 (描述, 建议, 可向医生咨询的示例问题)。"""
    desc_parts = []
    suggest_parts = []
    followup_questions = ""
    desc_parts.append(LAYMAN_WHAT_IS_DETECTION)
    desc_parts.append("")
    cls = report.get("classification")
    if cls:
        name = cls.get("class_name") or "unknown"
        confidence = cls.get("confidence")
        name_cn, meaning = LAYMAN_CLASS.get(name, (name, "建议由皮肤科医生进一步评估。"))
        desc_parts.append(f"【本张结果】本张图片检测结果最可能为：{name_cn}。")
        desc_parts.append(meaning)
        detail = LAYMAN_DETAIL.get(name)
        if detail:
            desc_parts.append("")
            desc_parts.append("【详细说明】" + detail)
        if confidence is not None:
            pct = round(confidence * 100)
            desc_parts.append("")
            if pct >= 80:
                desc_parts.append(f"【系统把握】系统对此判断的把握较高（约 {pct}%），但仍仅供参考。")
            elif pct >= 50:
                desc_parts.append(f"【系统把握】系统把握一般（约 {pct}%），建议结合医生面诊。")
            else:
                desc_parts.append(f"【系统把握】系统把握较低（约 {pct}%），强烈建议到医院确认。")
        followup_questions = LAYMAN_FOLLOWUP.get(name) or "您可携带本结果至皮肤科，向医生描述部位与变化，并询问下一步建议。"
        desc_parts.append("")
        desc_parts.append("【如需进一步了解】您可携带本结果至皮肤科门诊，向医生咨询例如：" + followup_questions + " 您也可根据自身情况继续向医生提问。")
    else:
        desc_parts.append("未进行分类分析。")
    if report.get("need_review"):
        suggest_parts.append("· 本次结果不确定性较高，建议到皮肤科或相关科室做进一步检查。")
    suggest_parts.append("· 上述「图片检测」结果仅表示系统对这张照片的分析结论，不能作为医学诊断，请以医院诊断为准。")
    suggest_parts.append("· 若皮肤上的疙瘩在短期内变大、变色、出血或破溃，请尽快就医。")

    # 若配置了讯飞星火，用大模型补充一句通俗说明
    spark_text = _try_spark_enhance(report)
    if spark_text:
        desc_parts.append("")
        desc_parts.append("【星火补充】" + spark_text)
    return "\n".join(desc_parts), "\n".join(suggest_parts), followup_questions


def _try_spark_enhance(report: Dict[str, Any]) -> str:
    """若已配置讯飞星火 API（HTTP 或 WebSocket），则调用大模型生成一句通俗补充说明；否则返回空字符串。"""
    summary = report.get("summary", "")
    cls = report.get("classification")
    name_cn = ""
    if cls:
        name = cls.get("class_name") or "unknown"
        name_cn = LAYMAN_CLASS.get(name, (name, ""))[0]
    user_content = (
        f"以下为皮肤影像分析结果（仅供参考，非诊断）：{summary}。"
        + (f"最可能类别：{name_cn}。" if name_cn else "")
        + "请用一两句话给患者写一句通俗建议或注意事项，不要重复病名，不要下诊断，仅限 80 字以内。"
    )
    system_prompt = "你是医学影像辅助说明助手，仅根据给出的分析结果用通俗语言给患者一句简短建议，不诊断、不替代医生。"
    # 优先使用 HTTP（星火深度推理接口），再回退到 WebSocket
    if IFLYTEK_API_PASSWORD and SPARK_HTTP_BASE_URL:
        try:
            from .spark_client import chat_http
            reply = chat_http(
                base_url=SPARK_HTTP_BASE_URL,
                api_password=IFLYTEK_API_PASSWORD,
                user_content=user_content,
                system_prompt=system_prompt,
                temperature=0.3,
                max_tokens=150,
                model=SPARK_HTTP_MODEL,
            )
            if reply:
                return reply.strip()
        except Exception:
            pass
    if IFLYTEK_APP_ID and IFLYTEK_API_KEY and IFLYTEK_API_SECRET:
        try:
            from .spark_client import chat as spark_chat
            reply = spark_chat(
                app_id=IFLYTEK_APP_ID,
                api_key=IFLYTEK_API_KEY,
                api_secret=IFLYTEK_API_SECRET,
                host=SPARK_HOST,
                path=IFLYTEK_SPARK_WS_PATH,
                domain=IFLYTEK_SPARK_DOMAIN,
                user_content=user_content,
                system_prompt=system_prompt,
                temperature=0.3,
                max_tokens=150,
            )
            return (reply or "").strip()
        except ImportError:
            pass
    return ""


class AgentEngine:
    """
    轻量级规则引擎与流程调度器：影像输入 → 预处理 → 分割/分类推理 → 报告生成。
    支持基于置信度与不确定性的简单决策逻辑。
    """

    def __init__(
        self,
        classifier=None,
        segmenter=None,
        class_names: Optional[List[str]] = None,
        device: str = "cpu",
    ):
        self.classifier = classifier
        self.segmenter = segmenter
        self.class_names = class_names or CLASS_NAMES
        self.device = device
        if torch is not None and "cuda" in device:
            if self.classifier is not None:
                self.classifier = self.classifier.to(device)
            if self.segmenter is not None:
                self.segmenter = self.segmenter.to(device)

    def run_classification(self, image: np.ndarray) -> Tuple[int, np.ndarray, float]:
        """单张图像分类，返回 类别索引、概率分布、置信度。"""
        if self.classifier is None or torch is None:
            return 0, np.zeros(len(self.class_names)), 0.0
        x = preprocess_image_for_classification(
            image, size=(IMG_SIZE, IMG_SIZE), mean=NORM_MEAN, std=NORM_STD
        )
        x = torch.from_numpy(x).float().permute(2, 0, 1).unsqueeze(0).to(self.device)
        self.classifier.eval()
        with torch.no_grad():
            logits = self.classifier(x)
            probs = F.softmax(logits, dim=1).cpu().numpy()[0]
        pred = int(probs.argmax())
        confidence = float(probs[pred])
        return pred, probs, confidence

    def _fallback_segmentation(self, image: np.ndarray) -> Tuple[np.ndarray, np.ndarray]:
        """无 UNet 时用 OpenCV 做简单分割，多策略避免全黑/全白。"""
        h, w = image.shape[:2]
        total = h * w

        def make_mask(channel: np.ndarray, inv: bool) -> np.ndarray:
            thresh_type = cv2.THRESH_BINARY_INV + cv2.THRESH_OTSU if inv else cv2.THRESH_BINARY + cv2.THRESH_OTSU
            _, m = cv2.threshold(channel, 0, 255, thresh_type)
            m = (m > 0).astype(np.uint8)
            kernel = cv2.getStructuringElement(cv2.MORPH_ELLIPSE, (5, 5))
            m = cv2.morphologyEx(m, cv2.MORPH_CLOSE, kernel)
            m = cv2.morphologyEx(m, cv2.MORPH_OPEN, kernel)
            return m

        gray = cv2.cvtColor(image, cv2.COLOR_RGB2GRAY)
        green = image[:, :, 1]
        best_mask = None
        best_ratio = 0.0
        for ch, name in [(gray, "gray"), (green, "green")]:
            for inv in [True, False]:
                m = make_mask(ch, inv)
                ratio = m.sum() / max(total, 1)
                if 0.02 <= ratio <= 0.98 and (best_mask is None or abs(ratio - 0.2) < abs(best_ratio - 0.2)):
                    best_mask = m
                    best_ratio = ratio
                if best_mask is None and ratio > 0:
                    best_mask = m
                    best_ratio = ratio
        if best_mask is None:
            best_mask = make_mask(gray, True)
            if best_mask.sum() == 0:
                best_mask = (1 - best_mask).astype(np.uint8)
        mask = best_mask
        prob_map = mask.astype(np.float32)
        return mask, prob_map

    def run_segmentation(self, image: np.ndarray) -> Tuple[np.ndarray, np.ndarray]:
        """单张图像分割，返回 二值 mask、原始 logits/概率图（可选）。"""
        if self.segmenter is None or torch is None:
            return self._fallback_segmentation(image)
        x = preprocess_image_for_segmentation(
            image, size=(SEG_SIZE, SEG_SIZE), mean=NORM_MEAN, std=NORM_STD
        )
        x = torch.from_numpy(x).float().permute(2, 0, 1).unsqueeze(0).to(self.device)
        self.segmenter.eval()
        with torch.no_grad():
            logits = self.segmenter(x)
            prob = F.softmax(logits, dim=1)[0, 1].cpu().numpy()
        mask = (prob > 0.5).astype(np.uint8)
        # 还原到原图尺寸
        mask = cv2.resize(mask, (image.shape[1], image.shape[0]), interpolation=cv2.INTER_NEAREST)
        prob_map = cv2.resize(prob.astype(np.float32), (image.shape[1], image.shape[0]))
        return mask, prob_map

    def run_pipeline(
        self,
        image: np.ndarray,
        do_seg: bool = True,
        do_clf: bool = True,
        uncertainty_threshold: float = 0.6,
    ) -> Tuple[Dict[str, Any], Optional[np.ndarray], Optional[np.ndarray]]:
        """
        端到端流程：分割（可选）→ 分类（可选）→ 基于置信度的决策与报告。
        uncertainty_threshold: 低于此置信度时标记为“需人工复核”。
        返回: (report, mask, prob_map)，mask/prob_map 供前端可视化。
        """
        report = {
            "classification": None,
            "segmentation": None,
            "decision": "normal",
            "need_review": False,
            "summary": "",
        }
        mask = None
        prob_map = None

        if do_seg:
            mask, prob_map = self.run_segmentation(image)
            report["segmentation"] = {
                "mask_shape": list(mask.shape),
                "lesion_area_ratio": float(mask.sum() / max(mask.size, 1)),
                "fallback": self.segmenter is None,
            }

        if do_clf and self.classifier is not None:
            pred_cls, probs, confidence = self.run_classification(image)
            report["classification"] = {
                "class_index": pred_cls,
                "class_name": self.class_names[pred_cls] if pred_cls < len(self.class_names) else "unknown",
                "confidence": confidence,
                "probabilities": {self.class_names[i]: float(probs[i]) for i in range(min(len(self.class_names), len(probs)))},
            }
            if confidence < uncertainty_threshold:
                report["need_review"] = True
                report["decision"] = "uncertain"
            else:
                report["decision"] = "auto"
            report["summary"] = (
                f"分类: {report['classification']['class_name']} (置信度: {confidence:.2%}). "
                + ("建议人工复核." if report["need_review"] else "")
            )
        else:
            report["summary"] = "仅执行分割；未执行分类或未加载分类模型。"

        report["layman_description"], report["layman_suggestions"], report["layman_followup"] = _build_layman_report(report)
        # 便于验证讯飞星火是否接入：若通俗描述中含【星火补充】则置位并提取内容
        if "【星火补充】" in report.get("layman_description", ""):
            report["spark_enhanced"] = True
            idx = report["layman_description"].index("【星火补充】") + len("【星火补充】")
            report["spark_supplement"] = report["layman_description"][idx:].split("\n")[0].strip()
        else:
            report["spark_enhanced"] = False
            report["spark_supplement"] = ""
        return report, mask, prob_map

    def generate_report_text(self, report: Dict[str, Any]) -> str:
        """生成可读的文本报告。"""
        lines = ["========== 医学图像分析报告 =========="]
        if report.get("classification"):
            c = report["classification"]
            lines.append(f"诊断类别: {c.get('class_name', 'N/A')}")
            lines.append(f"置信度: {c.get('confidence', 0):.2%}")
            lines.append("各类别概率: " + json.dumps(c.get("probabilities", {}), ensure_ascii=False))
        if report.get("segmentation"):
            s = report["segmentation"]
            lines.append(f"病灶区域占比: {s.get('lesion_area_ratio', 0):.2%}")
        lines.append(f"决策: {report.get('decision', 'N/A')}")
        lines.append("需人工复核: " + ("是" if report.get("need_review") else "否"))
        lines.append(report.get("summary", ""))
        return "\n".join(lines)
