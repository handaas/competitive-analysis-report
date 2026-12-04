#!/usr/bin/env python3
"""Deep L3 + L4 forensics for competitive-analysis-skill.

L3 (0 extra MCP calls):
  - Objective multi-dimension gap matrix (patent quality / bidding activity / risk exposure / scale / qualifications)
  - Relative strength & gap radar highlights (strictly single-enterprise safe: no rank claims when mode=single_baseline!)
  - Expansion cadence comparison (financing / recent cert velocity / bidding footprint)

L4 (optional cross-MCP probe via comp_cross_probe.py):
  - Hidden equity / controller / executive links among apparent competitors (表面竞品实为关联方)
  - Head-to-head shared buyer bidding clashes (招投标同买家正面交锋)
"""
from __future__ import annotations

from typing import Any, Dict, List, Mapping, Optional, Sequence


def _num(v: Any) -> Optional[float]:
    if v is None or isinstance(v, bool):
        return None
    if isinstance(v, (int, float)):
        return float(v)
    try:
        return float(str(v).replace(",", "").strip())
    except (ValueError, TypeError):
        return None


def _build_dry_run_cross_probe(entity_names: Sequence[str]) -> Dict[str, Any]:
    if len(entity_names) < 2:
        return {"probed_entities": len(entity_names), "hidden_links": [], "bidding_clashes": [], "errors": []}
    p0, p1 = entity_names[0], entity_names[1]
    p2 = entity_names[2] if len(entity_names) >= 3 else p1
    return {
        "probed_entities": len(entity_names),
        "hidden_links": [
            {
                "pair": f"{p1} ↔ {p2}" if p2 != p1 else f"{p0} ↔ {p1}",
                "link_type": "共同上层股东（样例演练）",
                "severity": "中警戒（交叉股权背景）",
                "evidence": "共同上层机构股东：华创产业投资合伙企业(L2/12.5% vs L2/8.0%)（样例演示）",
            }
        ],
        "bidding_clashes": [
            {
                "buyer": "某省级数字化转型建设集团（样例买家）",
                "competitor_count": 2,
                "participants": f"{p0}(2次) vs {p1}(3次)",
                "total_bids": 5,
                "sample_projects": "智慧园区综合管控平台升级招标；智能制造产线数字化改造项目（样例）",
            }
        ],
        "errors": [],
    }


def build_comp_forensics(
    benchmark_model: Mapping[str, Any],
    *,
    probe_result: Optional[Mapping[str, Any]] = None,
    dry_run: bool = False,
    deep_probe_enabled: bool = True,
) -> Dict[str, Any]:
    """Compute L3 multi-dim gap matrix/strength-gap/expansion cadence + L4 hidden links & bidding clashes."""
    mode = str(benchmark_model.get("mode") or "single_baseline")
    entities = [dict(e) for e in (benchmark_model.get("entities") or []) if isinstance(e, Mapping)]
    entity_names = [str(e.get("name") or "-") for e in entities]
    primary = entities[0] if entities else {}
    peers = entities[1:] if len(entities) > 1 else []

    # 1. Objective multi-dimension gap matrix (zero fabrication for missing values)
    gap_dims: Sequence[tuple[str, str, str, bool]] = (
        ("专利总量(件)", "patent_total", "创新广度", False),
        ("发明授权数(件)", "invention_lic", "专利硬核质量", False),
        ("有效商标数(件)", "tm_valid", "品牌资产沉淀", False),
        ("资质证书数(项)", "cert_total", "行业准入壁垒", False),
        ("招投标总量(条)", "bidding_total", "公开市场活跃度", False),
        ("融资次数(轮)", "financing_count", "资本扩张节奏", False),
        ("负面舆情(条)", "news_negative", "声誉风险暴露（越低越优）", True),
    )

    gap_matrix: List[Dict[str, Any]] = []
    strengths: List[str] = []
    gaps: List[str] = []

    for label, key, domain_hint, lower_better in gap_dims:
        p_val = _num(primary.get(key))
        peer_vals = [(_num(pe.get(key)), str(pe.get("name") or "-")) for pe in peers if _num(pe.get(key)) is not None]
        if mode == "multi_benchmark" and peer_vals:
            avg_peer = round(sum(v for v, _ in peer_vals) / len(peer_vals), 1)
            max_v, max_nm = max(peer_vals, key=lambda x: x[0])
            min_v, min_nm = min(peer_vals, key=lambda x: x[0])
            if p_val is None:
                position = "主企未披露（保持缺失，不补0）"
                delta_str = "-"
            else:
                diff = round(p_val - avg_peer, 1)
                delta_str = f"{diff:+.1f}"
                if lower_better:
                    if p_val <= avg_peer:
                        position = "风险暴露低于/持平样本均值"
                        if p_val < avg_peer:
                            strengths.append(f"{label}：主企 {int(p_val)} 条低于对标均值（约 {avg_peer} 条）")
                    else:
                        position = "风险暴露高于样本均值（需重点核验）"
                        gaps.append(f"{label}：主企 {int(p_val)} 条高于对标均值（约 {avg_peer} 条）")
                else:
                    if p_val > avg_peer * 1.1:
                        position = "高于对标样本均值"
                        strengths.append(f"{label}：主企 {int(p_val)} 优于对标均值（约 {avg_peer}）")
                    elif p_val < avg_peer * 0.9:
                        position = "低于对标样本均值（存在客观差距）"
                        gaps.append(f"{label}：主企 {int(p_val)} 低于对标均值（约 {avg_peer}，最高为 {max_nm} {int(max_v)}）")
                    else:
                        position = "与对标样本均值基本持平"
            gap_matrix.append({
                "dimension": domain_hint,
                "metric": label,
                "primary_val": int(p_val) if (p_val is not None and p_val.is_integer()) else (p_val if p_val is not None else "-"),
                "peer_avg": f"约 {avg_peer}",
                "peer_extreme": f"{min_nm[:10]}({int(min_v)})" if lower_better else f"{max_nm[:10]}({int(max_v)})",
                "delta": delta_str,
                "position": position,
            })
        else:
            # Single-enterprise baseline: strictly objective observation, zero rank or leading claims
            gap_matrix.append({
                "dimension": domain_hint,
                "metric": label,
                "primary_val": int(p_val) if (p_val is not None and p_val.is_integer()) else (p_val if p_val is not None else "-"),
                "peer_avg": "-",
                "peer_extreme": "-",
                "delta": "-",
                "position": "单企基线客观事实（无横向对标池，不作排名）" if p_val is not None else "未披露/未返回",
            })

    # Patent quality ratio (invention_lic / patent_total) per entity
    expansion_cadence: List[Dict[str, Any]] = []
    for e in entities:
        pt = _num(e.get("patent_total"))
        il = _num(e.get("invention_lic"))
        inv_share = f"约 {round(il / pt * 100, 1)}%" if (pt and pt > 0 and il is not None) else "-"
        expansion_cadence.append({
            "entity": e.get("name", "-"),
            "role": "研究主企" if e.get("role") == "primary" else "对标竞品",
            "inv_quality_ratio": inv_share,
            "cert_recent_year": e.get("cert_year") if e.get("cert_year") is not None else "-",
            "financing_count": e.get("financing_count") if e.get("financing_count") is not None else "-",
            "bidding_total": e.get("bidding_total") if e.get("bidding_total") is not None else "-",
            "staff": e.get("staff_display", "-"),
        })

    # L4 Cross-MCP hidden links & bidding clashes
    if not deep_probe_enabled:
        cross_probe = {"probed_entities": 0, "hidden_links": [], "bidding_clashes": [], "errors": []}
    elif probe_result is not None:
        cross_probe = {
            "probed_entities": int(probe_result.get("probed_entities") or 0),
            "hidden_links": list(probe_result.get("hidden_links") or []),
            "bidding_clashes": list(probe_result.get("bidding_clashes") or []),
            "errors": list(probe_result.get("errors") or []),
        }
    elif dry_run and mode == "multi_benchmark":
        cross_probe = _build_dry_run_cross_probe(entity_names)
    else:
        cross_probe = {"probed_entities": len(entity_names) if mode == "multi_benchmark" else 0, "hidden_links": [], "bidding_clashes": [], "errors": []}

    return {
        "deep_probe_enabled": bool(deep_probe_enabled),
        "mode": mode,
        "gap_matrix": gap_matrix,
        "strength_highlights": strengths,
        "gap_highlights": gaps,
        "expansion_cadence": expansion_cadence,
        "hidden_links": cross_probe["hidden_links"],
        "bidding_clashes": cross_probe["bidding_clashes"],
        "probed_entities": cross_probe["probed_entities"],
        "probe_errors": cross_probe["errors"],
        "summary_kpis": {
            "entities_count": len(entities),
            "strength_dims": len(strengths),
            "gap_dims": len(gaps),
            "hidden_links_count": len(cross_probe["hidden_links"]) if deep_probe_enabled else 0,
            "bidding_clashes_count": len(cross_probe["bidding_clashes"]) if deep_probe_enabled else 0,
            "probed_entities": cross_probe["probed_entities"] if deep_probe_enabled else 0,
        },
    }
