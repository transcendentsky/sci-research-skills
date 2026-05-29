#!/usr/bin/env python3
"""Detect basic hardware and environment information for Phase A.

The script uses only the Python standard library and writes a JSON profile.
It is intentionally conservative: missing values are recorded as null or
unknown instead of inferred from unreliable signals.
"""

from __future__ import annotations

import argparse
import json
import os
import platform
import shutil
import subprocess
import sys
from datetime import datetime, timezone
from pathlib import Path
from typing import Any


def _run(cmd: list[str], timeout: float = 5.0) -> tuple[int, str, str]:
    try:
        proc = subprocess.run(
            cmd,
            check=False,
            capture_output=True,
            text=True,
            timeout=timeout,
        )
        return proc.returncode, proc.stdout.strip(), proc.stderr.strip()
    except Exception as exc:  # noqa: BLE001
        return 127, "", str(exc)


def _bytes_to_gib(value: int | None) -> float | None:
    if value is None:
        return None
    return round(value / (1024**3), 2)


def _detect_memory_bytes() -> int | None:
    system = platform.system().lower()
    if system == "darwin" and shutil.which("sysctl"):
        code, out, _ = _run(["sysctl", "-n", "hw.memsize"])
        if code == 0 and out.isdigit():
            return int(out)

    if system == "linux":
        meminfo = Path("/proc/meminfo")
        if meminfo.exists():
            for line in meminfo.read_text(encoding="utf-8", errors="ignore").splitlines():
                if line.startswith("MemTotal:"):
                    parts = line.split()
                    if len(parts) >= 2 and parts[1].isdigit():
                        return int(parts[1]) * 1024

    if system == "windows":
        code, out, _ = _run(
            ["wmic", "computersystem", "get", "TotalPhysicalMemory", "/value"]
        )
        if code == 0:
            for line in out.splitlines():
                if line.startswith("TotalPhysicalMemory="):
                    raw = line.split("=", 1)[1].strip()
                    if raw.isdigit():
                        return int(raw)

    if hasattr(os, "sysconf"):
        try:
            pages = os.sysconf("SC_PHYS_PAGES")
            page_size = os.sysconf("SC_PAGE_SIZE")
            if isinstance(pages, int) and isinstance(page_size, int):
                return pages * page_size
        except (OSError, ValueError):
            return None
    return None


def _detect_cpu() -> dict[str, Any]:
    cpu: dict[str, Any] = {
        "architecture": platform.machine() or None,
        "processor": platform.processor() or None,
        "logical_cores": os.cpu_count(),
        "physical_cores": None,
        "model": None,
    }
    system = platform.system().lower()

    if system == "darwin" and shutil.which("sysctl"):
        for key, field in (
            ("machdep.cpu.brand_string", "model"),
            ("hw.physicalcpu", "physical_cores"),
            ("hw.logicalcpu", "logical_cores"),
        ):
            code, out, _ = _run(["sysctl", "-n", key])
            if code == 0 and out:
                cpu[field] = int(out) if out.isdigit() else out

    elif system == "linux":
        cpuinfo = Path("/proc/cpuinfo")
        if cpuinfo.exists():
            for line in cpuinfo.read_text(encoding="utf-8", errors="ignore").splitlines():
                if line.lower().startswith("model name"):
                    cpu["model"] = line.split(":", 1)[1].strip()
                    break
        if shutil.which("lscpu"):
            code, out, _ = _run(["lscpu"])
            if code == 0:
                for line in out.splitlines():
                    if line.startswith("Core(s) per socket:"):
                        cores = line.split(":", 1)[1].strip()
                    elif line.startswith("Socket(s):"):
                        sockets = line.split(":", 1)[1].strip()
                        try:
                            cpu["physical_cores"] = int(cores) * int(sockets)  # type: ignore[name-defined]
                        except Exception:  # noqa: BLE001
                            pass

    elif system == "windows":
        code, out, _ = _run(["wmic", "cpu", "get", "Name,NumberOfCores", "/value"])
        if code == 0:
            for line in out.splitlines():
                if line.startswith("Name="):
                    cpu["model"] = line.split("=", 1)[1].strip()
                elif line.startswith("NumberOfCores="):
                    raw = line.split("=", 1)[1].strip()
                    if raw.isdigit():
                        cpu["physical_cores"] = int(raw)

    return cpu


def _detect_nvidia() -> list[dict[str, Any]]:
    if not shutil.which("nvidia-smi"):
        return []
    query = "name,memory.total,driver_version,cuda_version"
    code, out, _ = _run(
        [
            "nvidia-smi",
            f"--query-gpu={query}",
            "--format=csv,noheader,nounits",
        ]
    )
    if code != 0 or not out:
        return []
    gpus = []
    for line in out.splitlines():
        parts = [p.strip() for p in line.split(",")]
        if len(parts) >= 4:
            gpus.append(
                {
                    "vendor": "NVIDIA",
                    "name": parts[0],
                    "memory_mb": int(parts[1]) if parts[1].isdigit() else None,
                    "driver_version": parts[2] or None,
                    "cuda_version": parts[3] or None,
                }
            )
    return gpus


def _detect_amd() -> list[dict[str, Any]]:
    if not shutil.which("rocm-smi"):
        return []
    code, out, _ = _run(["rocm-smi", "--showproductname", "--showmeminfo", "vram"])
    if code != 0 or not out:
        return []
    return [{"vendor": "AMD", "name": "ROCm GPU detected", "raw": out}]


def _parse_vram_to_mb(text: str) -> int | None:
    cleaned = text.strip().lower().replace(",", "")
    numbers = [float(x) for x in cleaned.split() if x.replace(".", "", 1).isdigit()]
    if not numbers:
        return None
    value = numbers[0]
    if "gb" in cleaned or "gib" in cleaned:
        return int(value * 1024)
    if "mb" in cleaned or "mib" in cleaned:
        return int(value)
    return None


def _detect_macos_gpu() -> list[dict[str, Any]]:
    if platform.system().lower() != "darwin" or not shutil.which("system_profiler"):
        return []
    code, out, _ = _run(["system_profiler", "SPDisplaysDataType"], timeout=10.0)
    if code != 0 or not out:
        return []
    gpus: list[dict[str, Any]] = []
    current: dict[str, Any] | None = None
    for raw in out.splitlines():
        line = raw.strip()
        if line.startswith("Chipset Model:"):
            if current and current.get("name"):
                gpus.append(current)
            current = {"vendor": "Apple/macOS", "name": line.split(":", 1)[1].strip()}
        elif current and line.startswith("Vendor:"):
            current["vendor"] = line.split(":", 1)[1].strip()
        elif current and line.startswith("VRAM"):
            current["memory"] = line.split(":", 1)[1].strip()
            current["memory_mb"] = _parse_vram_to_mb(current["memory"])
        elif current and line.startswith("Metal Support:"):
            current["metal_support"] = line.split(":", 1)[1].strip()
    if current and current.get("name"):
        gpus.append(current)
    return gpus


def _detect_lspci_gpu() -> list[dict[str, Any]]:
    if not shutil.which("lspci"):
        return []
    code, out, _ = _run(["lspci"])
    if code != 0:
        return []
    rows = []
    for line in out.splitlines():
        lower = line.lower()
        if "vga compatible controller" in lower or "3d controller" in lower:
            rows.append({"vendor": "unknown", "name": line})
    return rows


def _detect_gpus() -> list[dict[str, Any]]:
    seen: set[str] = set()
    gpus: list[dict[str, Any]] = []
    for detector in (_detect_nvidia, _detect_amd, _detect_macos_gpu, _detect_lspci_gpu):
        for gpu in detector():
            key = json.dumps(gpu, sort_keys=True)
            if key not in seen:
                seen.add(key)
                gpus.append(gpu)
    return gpus


def _summarize_gpu(
    gpus: list[dict[str, Any]], memory_bytes: int | None
) -> dict[str, Any]:
    if not gpus:
        return {
            "has_gpu": False,
            "gpu_type": "cpu",
            "gpu_name": "CPU only",
            "vram_mb": None,
            "tier": "cpu_only",
            "warning": "No GPU detected; use CPU-only or lightweight experiment settings.",
        }

    primary = gpus[0]
    vendor = str(primary.get("vendor", "")).lower()
    name = str(primary.get("name", "Unknown GPU"))
    vram_mb = primary.get("memory_mb")
    if not isinstance(vram_mb, int):
        vram_mb = None

    if "nvidia" in vendor:
        gpu_type = "cuda"
    elif platform.system().lower() == "darwin" or "apple" in vendor or "apple" in name.lower():
        gpu_type = "mps"
        if vram_mb is None and memory_bytes is not None:
            # Apple Silicon uses unified memory; report it as the practical
            # accelerator memory ceiling for planning purposes.
            vram_mb = int(memory_bytes / (1024**2))
    else:
        gpu_type = "cpu"

    if gpu_type == "cuda":
        if vram_mb is not None and vram_mb >= 16000:
            tier = "high"
            warning = ""
        elif vram_mb is not None and vram_mb >= 6000:
            tier = "limited"
            warning = "CUDA GPU detected with limited VRAM; prefer smaller models, batches, and datasets."
        else:
            tier = "limited"
            warning = "CUDA GPU detected but VRAM is unknown or low; validate memory before large experiments."
    elif gpu_type == "mps":
        if vram_mb is not None and vram_mb >= 24000:
            tier = "high"
            warning = "Apple MPS detected with unified memory; verify framework support before GPU-heavy experiments."
        else:
            tier = "limited"
            warning = "Apple MPS detected; use conservative batch sizes and confirm PyTorch MPS compatibility."
    else:
        tier = "cpu_only"
        warning = "A display adapter was detected but no supported CUDA or MPS accelerator was identified."

    return {
        "has_gpu": gpu_type in {"cuda", "mps"},
        "gpu_type": gpu_type,
        "gpu_name": name,
        "vram_mb": vram_mb,
        "tier": tier,
        "warning": warning,
    }


def build_profile() -> dict[str, Any]:
    memory_bytes = _detect_memory_bytes()
    gpus = _detect_gpus()
    gpu_summary = _summarize_gpu(gpus, memory_bytes)
    return {
        "generated_at": datetime.now(timezone.utc).isoformat(),
        **gpu_summary,
        "os": {
            "system": platform.system(),
            "release": platform.release(),
            "version": platform.version(),
            "platform": platform.platform(),
        },
        "python": {
            "executable": sys.executable,
            "version": platform.python_version(),
        },
        "cpu": _detect_cpu(),
        "memory": {
            "total_bytes": memory_bytes,
            "total_gib": _bytes_to_gib(memory_bytes),
        },
        "gpu_devices": gpus,
    }


def main() -> int:
    parser = argparse.ArgumentParser()
    parser.add_argument(
        "--output",
        default="hardware_profile.json",
        help="Path to write hardware profile JSON.",
    )
    args = parser.parse_args()

    profile = build_profile()
    output = Path(args.output)
    output.parent.mkdir(parents=True, exist_ok=True)
    output.write_text(json.dumps(profile, indent=2), encoding="utf-8")
    print(str(output))
    return 0


if __name__ == "__main__":
    raise SystemExit(main())
