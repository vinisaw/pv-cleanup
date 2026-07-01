"""Filtros Jinja2 para pv_cleanup."""

from __future__ import annotations

from typing import Any


def pv_cleanup_workload_entry(resource: dict[str, Any]) -> dict[str, Any]:
    return {
        "kind": resource["kind"],
        "name": resource["metadata"]["name"],
        "replicas": resource.get("spec", {}).get("replicas", 0) or 0,
    }


def pv_cleanup_namespace_summary(namespace: str, items: list[dict[str, Any]]) -> dict[str, Any]:
    ns_items = [i for i in items if i.get("namespace") == namespace]
    servers = sorted({i.get("server", "") for i in ns_items if i.get("server")})
    return {
        "namespace": namespace,
        "pv_count": len(ns_items),
        "servers": servers,
    }


def _normalize_ns_list(value: Any) -> list[str]:
    if not value:
        return []
    if isinstance(value, str):
        return [part.strip() for part in value.split(",") if part.strip()]
    if isinstance(value, list):
        return [str(part).strip() for part in value if str(part).strip()]
    return []


def _item_lote(item: dict[str, Any]) -> str:
    for key in ("lote", "batch", "LOTE", "BATCH"):
        raw = item.get(key)
        if raw is not None and str(raw).strip():
            return str(raw).strip()
    return ""


def pv_cleanup_all_namespaces(items: list[dict[str, Any]]) -> list[str]:
    return sorted({str(i.get("namespace", "")).strip() for i in items if i.get("namespace")})


def pv_cleanup_select_batch_namespaces(
    items: list[dict[str, Any]],
    target_namespaces: Any = None,
    target_batch: Any = None,
    batch_number: int = 0,
    batch_size: int = 0,
) -> list[str]:
    working = items
    batch_key = str(target_batch).strip() if target_batch not in (None, "", False) else ""
    if batch_key:
        working = [i for i in working if _item_lote(i) == batch_key]

    all_ns = pv_cleanup_all_namespaces(working)
    explicit = _normalize_ns_list(target_namespaces)
    if explicit:
        known = set(all_ns)
        return [ns for ns in explicit if ns in known]

    batch_number = int(batch_number or 0)
    batch_size = int(batch_size or 0)
    if batch_number > 0 and batch_size > 0:
        start = (batch_number - 1) * batch_size
        return all_ns[start : start + batch_size]

    return all_ns


def pv_cleanup_batch_overview(items: list[dict[str, Any]], batch_size: int = 10) -> dict[str, Any]:
    all_ns = pv_cleanup_all_namespaces(items)
    lots: dict[str, set[str]] = {}
    has_lote = False
    for item in items:
        lote = _item_lote(item)
        ns = str(item.get("namespace", "")).strip()
        if not ns:
            continue
        if lote:
            has_lote = True
            lots.setdefault(lote, set()).add(ns)
        else:
            lots.setdefault("_sem_lote", set()).add(ns)

    batch_size = int(batch_size or 10)
    pages = []
    if batch_size > 0 and all_ns:
        for page in range(0, (len(all_ns) + batch_size - 1) // batch_size):
            chunk = all_ns[page * batch_size : (page + 1) * batch_size]
            pages.append({"batch_number": page + 1, "namespaces": chunk, "count": len(chunk)})

    lot_summaries = [
        {"lote": lote, "namespace_count": len(namespaces), "namespaces": sorted(namespaces)}
        for lote, namespaces in sorted(lots.items(), key=lambda pair: pair[0])
    ]

    return {
        "total_pvs": len(items),
        "total_namespaces": len(all_ns),
        "has_lote_column": has_lote,
        "lots": lot_summaries,
        "pages": pages,
        "batch_size": batch_size,
    }


class FilterModule:
    def filters(self) -> dict[str, Any]:
        return {
            "pv_cleanup_workload_entry": pv_cleanup_workload_entry,
            "pv_cleanup_namespace_summary": pv_cleanup_namespace_summary,
            "pv_cleanup_all_namespaces": pv_cleanup_all_namespaces,
            "pv_cleanup_select_batch_namespaces": pv_cleanup_select_batch_namespaces,
            "pv_cleanup_batch_overview": pv_cleanup_batch_overview,
        }
