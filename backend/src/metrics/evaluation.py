"""评估指标：敏感性、特异性、精确率、召回率、F1、Dice、ROC-AUC。"""
import numpy as np
from typing import List, Optional, Tuple, Dict, Any
from sklearn.metrics import (
    accuracy_score,
    precision_score,
    recall_score,
    f1_score,
    confusion_matrix,
    roc_auc_score,
    roc_curve,
)

try:
    import torch
except ImportError:
    torch = None


def _to_numpy(x: Any) -> np.ndarray:
    if torch is not None and isinstance(x, torch.Tensor):
        return x.detach().cpu().numpy()
    return np.asarray(x)


def compute_clf_metrics(
    y_true: Any,
    y_pred: Any,
    y_score: Optional[Any] = None,
    num_classes: Optional[int] = None,
    class_names: Optional[List[str]] = None,
) -> Dict[str, Any]:
    """分类任务：敏感性、特异性、精确率、召回率、F1、混淆矩阵、AUC（若提供 y_score）。"""
    y_true = _to_numpy(y_true).ravel()
    y_pred = _to_numpy(y_pred).ravel()
    n = len(y_true)
    if n == 0:
        return {}

    out = {
        "accuracy": float(accuracy_score(y_true, y_pred)),
        "precision_macro": float(precision_score(y_true, y_pred, average="macro", zero_division=0)),
        "recall_macro": float(recall_score(y_true, y_pred, average="macro", zero_division=0)),
        "f1_macro": float(f1_score(y_true, y_pred, average="macro", zero_division=0)),
        "precision_weighted": float(
            precision_score(y_true, y_pred, average="weighted", zero_division=0)
        ),
        "recall_weighted": float(
            recall_score(y_true, y_pred, average="weighted", zero_division=0)
        ),
        "f1_weighted": float(f1_score(y_true, y_pred, average="weighted", zero_division=0)),
        "confusion_matrix": confusion_matrix(y_true, y_pred).tolist(),
    }

    # 二分类时计算敏感性、特异性
    if num_classes is None:
        num_classes = int(max(y_true.max(), y_pred.max()) + 1)
    if num_classes == 2:
        tn, fp, fn, tp = confusion_matrix(y_true, y_pred).ravel()
        out["sensitivity"] = float(tp / (tp + fn)) if (tp + fn) > 0 else 0.0
        out["specificity"] = float(tn / (tn + fp)) if (tn + fp) > 0 else 0.0

    if y_score is not None:
        y_score = _to_numpy(y_score)
        if y_score.ndim == 2 and y_score.shape[1] == 2:
            y_score = y_score[:, 1]
        try:
            if num_classes == 2:
                out["auc"] = float(roc_auc_score(y_true, y_score))
            else:
                out["auc"] = float(
                    roc_auc_score(y_true, y_score, multi_class="ovr", average="macro")
                )
        except Exception:
            out["auc"] = None

    if class_names:
        out["class_names"] = class_names
    return out


def compute_seg_metrics(
    pred_mask: Any,
    true_mask: Any,
    num_classes: int = 2,
    reduce: bool = True,
) -> Dict[str, Any]:
    """分割任务：Dice、IoU（按类）。pred/true: (N,1,H,W) 或 (N,H,W)，取值 0..num_classes-1。"""
    pred = _to_numpy(pred_mask).astype(np.int32)
    true = _to_numpy(true_mask).astype(np.int32)
    if pred.ndim == 4:
        pred = pred.squeeze(1)
    if true.ndim == 4:
        true = true.squeeze(1)
    pred = pred.ravel()
    true = true.ravel()

    results = {}
    for c in range(1, num_classes):
        p = (pred == c)
        t = (true == c)
        intersection = (p & t).sum()
        union = p.sum() + t.sum()
        dice = (2 * intersection) / (union + 1e-8)
        iou = intersection / (p.sum() + t.sum() - intersection + 1e-8)
        results[f"dice_class_{c}"] = float(dice)
        results[f"iou_class_{c}"] = float(iou)
    if reduce and results:
        results["dice_mean"] = float(np.mean([v for k, v in results.items() if k.startswith("dice_")]))
        results["iou_mean"] = float(np.mean([v for k, v in results.items() if k.startswith("iou_")]))
    return results
