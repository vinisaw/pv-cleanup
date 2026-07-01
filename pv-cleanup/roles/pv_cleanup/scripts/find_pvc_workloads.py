#!/usr/bin/env python3
"""Encontra Deployments/StatefulSets que montam PVCs informados."""

from __future__ import annotations

import json
import sys
from typing import Any


def _pod_mounts_pvc(pod: dict[str, Any], pvc_names: set[str]) -> bool:
    for volume in pod.get("spec", {}).get("volumes", []) or []:
        claim = volume.get("persistentVolumeClaim", {})
        if claim.get("claimName") in pvc_names:
            return True
    return False


def _owner_workload(
    workloads: dict[str, dict[str, Any]], pod: dict[str, Any]
) -> dict[str, Any] | None:
    for ref in pod.get("metadata", {}).get("ownerReferences", []) or []:
        kind = ref.get("kind", "")
        name = ref.get("name", "")
        if kind in ("Deployment", "StatefulSet"):
            return workloads.get(f"{kind}/{name}")
        if kind == "ReplicaSet":
            rs = workloads.get(f"ReplicaSet/{name}")
            if not rs:
                continue
            for rs_ref in rs.get("metadata", {}).get("ownerReferences", []) or []:
                if rs_ref.get("kind") == "Deployment":
                    return workloads.get(f"Deployment/{rs_ref.get('name')}")
    return None


def find_mounting_pods(payload: dict[str, Any]) -> dict[str, Any]:
    pvc_names = set(payload.get("pvc_names") or [])
    pods = payload.get("pods") or []
    mounting: list[dict[str, Any]] = []

    for pod in pods:
        if not _pod_mounts_pvc(pod, pvc_names):
            continue
        meta = pod.get("metadata", {})
        mounted = sorted(
            {
                volume.get("persistentVolumeClaim", {}).get("claimName")
                for volume in pod.get("spec", {}).get("volumes", []) or []
                if volume.get("persistentVolumeClaim", {}).get("claimName") in pvc_names
            }
        )
        mounting.append(
            {
                "name": meta.get("name", ""),
                "namespace": meta.get("namespace", ""),
                "phase": pod.get("status", {}).get("phase", ""),
                "pvc_names": mounted,
            }
        )

    return {"pods": sorted(mounting, key=lambda item: item["name"])}


def find_workloads(payload: dict[str, Any]) -> dict[str, Any]:
    pvc_names = set(payload.get("pvc_names") or [])
    pods = payload.get("pods") or []
    raw_workloads = (payload.get("deployments") or []) + (payload.get("statefulsets") or [])
    raw_workloads += payload.get("replicasets") or []

    workloads = {f"{w['kind']}/{w['metadata']['name']}": w for w in raw_workloads}
    found: dict[str, dict[str, Any]] = {}

    for pod in pods:
        if not _pod_mounts_pvc(pod, pvc_names):
            continue
        owner = _owner_workload(workloads, pod)
        if owner is None:
            continue
        kind = owner["kind"]
        name = owner["metadata"]["name"]
        key = f"{kind}/{name}"
        if key in found:
            continue
        replicas = owner.get("spec", {}).get("replicas")
        found[key] = {
            "kind": kind,
            "name": name,
            "replicas": replicas if replicas is not None else 0,
        }

    return {"workloads": sorted(found.values(), key=lambda w: (w["kind"], w["name"]))}


def main() -> None:
    payload = json.load(sys.stdin)
    if payload.get("mode") == "mounting_pods":
        json.dump(find_mounting_pods(payload), sys.stdout)
    else:
        json.dump(find_workloads(payload), sys.stdout)


if __name__ == "__main__":
    main()
