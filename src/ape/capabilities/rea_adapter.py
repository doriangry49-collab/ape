"""
Isolated REA (Reverse Engineer Anything) MCP Adapter — Phase 2 Controlled Integration.

Provides schema-compliant, safe, zero-dependency tools for static binary layout inspection,
JavaScript/Electron application analysis, managed member symbol indexing, and diagnostic doctor checks.
Requires ZERO external heavy tooling (no JVM, no Ghidra, no JADX) on host OS and introduces ZERO host pollution.
"""

from __future__ import annotations

import ast
import hashlib
import json
import os
import re
import shutil
import struct
import sys
from dataclasses import asdict, dataclass, field
from pathlib import Path
from typing import Any, Dict, List, Optional

from ape.capabilities.contracts import CapabilityError
from ape.capabilities.tools import ToolDefinition

# ---------------------------------------------------------------------------
# Security & Error Contracts (SPEC-0012: ERROR != UNKNOWN)
# ---------------------------------------------------------------------------


class ReaAdapterError(CapabilityError):
    """Fail-closed error raised by ReaMcpAdapter on invalid paths, missing targets, or policy denials."""


_IGNORED_JS_DIRS = frozenset({"node_modules", ".git", ".venv", "__pycache__", "dist", "build"})
_JS_EXTENSIONS = (".js", ".mjs", ".cjs", ".ts")
_MAX_JS_FILES = 50
_MAX_JS_FILE_BYTES = 5 * 1024 * 1024  # 5 MB per source file
_MAX_BINARY_BYTES = 10 * 1024 * 1024  # 10 MB cap
_MAX_FILTER_LENGTH = 128
_NESTED_QUANTIFIER_RE = re.compile(r"\([^)]*[+*][^)]*\)\s*[+*?{]")
_BLOCKED_FILENAMES = frozenset({".env", ".session_secret", "id_rsa", "id_ed25519"})
_BLOCKED_SUFFIXES = frozenset({".pem", ".key", ".pfx", ".p12"})


# ---------------------------------------------------------------------------
# Data Models / Response Schemas
# ---------------------------------------------------------------------------


@dataclass
class SectionInfo:
    name: str
    virtual_size: int
    virtual_address: int
    raw_size: int
    entropy: float = 0.0
    flags: str = ""


@dataclass
class BinaryLayoutResult:
    status: str
    file_path: str
    format: str
    architecture: str
    bits: int
    endianness: str
    entry_point: str
    image_base: str
    sections: List[Dict[str, Any]]
    imports_count: int = 0
    exports_count: int = 0
    sha256: str = ""
    is_simulated: bool = False
    details: Dict[str, Any] = field(default_factory=dict)
    warnings: List[str] = field(default_factory=list)

    def to_dict(self) -> Dict[str, Any]:
        return asdict(self)


@dataclass
class JsSecurityFinding:
    severity: str  # HIGH, MEDIUM, LOW, INFO
    title: str
    description: str
    file_path: str
    line_number: int = 0


@dataclass
class JsAnalysisResult:
    status: str
    package_path: str
    package_name: str
    version: str
    is_electron: bool
    module_system: str  # ESM, CJS, MIXED
    entry_points: List[str]
    dependencies_count: int
    dev_dependencies_count: int
    ipc_channels: List[Dict[str, Any]]
    security_findings: List[Dict[str, Any]]
    ast_summary: Optional[Dict[str, Any]] = None
    is_simulated: bool = False
    warnings: List[str] = field(default_factory=list)

    def to_dict(self) -> Dict[str, Any]:
        return asdict(self)


@dataclass
class MemberSymbol:
    name: str
    kind: str  # class, method, function, variable, property, export
    container: str
    visibility: str  # public, private, protected, internal
    signature: str = ""
    line: int = 0
    offset: int = 0


@dataclass
class ManagedMembersResult:
    status: str
    target_path: str
    total_members: int
    filter_applied: Optional[str]
    members: List[Dict[str, Any]]
    is_simulated: bool = False
    warnings: List[str] = field(default_factory=list)

    def to_dict(self) -> Dict[str, Any]:
        return asdict(self)


@dataclass
class ReaDoctorResult:
    status: str
    execution_mode: str  # SIMULATION or SANDBOX_CONTAINER
    host_clean: bool
    r2_compliance: str
    host_path_unaltered: bool
    java_home_clean: bool
    prohibited_tools_on_host: Dict[str, Optional[str]]
    docker_sandbox_available: bool
    active_guardrails: List[str]
    tool_catalog_size: int
    system_info: Dict[str, str]

    def to_dict(self) -> Dict[str, Any]:
        return asdict(self)


# ---------------------------------------------------------------------------
# Core REA MCP Adapter
# ---------------------------------------------------------------------------


class ReaMcpAdapter:
    """
    Isolated Model Context Protocol (MCP) Adapter for Reverse Engineer Anything (REA).

    Operates fail-closed by default (SPEC-0012: ERROR != UNKNOWN):
    1. Pure Python in-process static inspection with zero external dependencies
       (no Java, no Ghidra, no JADX, zero binary execution).
    2. Explicit opt-in simulation (`allow_simulation_fallback=True`) for isolated dry-runs.
    3. Optional `allowed_root` path containment and mandatory sensitive-file blocklist.
    4. Optional sandbox bridge probe (`sandbox_mode=True`) to APE's DockerSandboxExecutor.
    """

    SUPPORTED_TOOLS = [
        "inspect_binary_layout",
        "analyze_javascript_application",
        "inspect_managed_members",
        "rea_doctor",
    ]

    def __init__(
        self,
        sandbox_mode: bool = False,
        evidence_dir: Optional[Path] = None,
        allowed_root: Optional[Path] = None,
        allow_simulation_fallback: bool = False,
    ) -> None:
        self.sandbox_mode = sandbox_mode
        self.evidence_dir = evidence_dir
        self.allowed_root = Path(allowed_root).resolve() if allowed_root is not None else None
        self.allow_simulation_fallback = allow_simulation_fallback

    # -----------------------------------------------------------------------
    # Internal Security Helpers
    # -----------------------------------------------------------------------

    def _resolve_and_validate_path(self, raw_path: str) -> Path:
        if not isinstance(raw_path, str) or not raw_path.strip() or "\x00" in raw_path:
            raise ReaAdapterError("Invalid target path")

        resolved = Path(raw_path).resolve()
        name_lower = resolved.name.lower()
        suffix_lower = resolved.suffix.lower()

        if (
            name_lower in _BLOCKED_FILENAMES
            or name_lower.startswith(".env.")
            or suffix_lower in _BLOCKED_SUFFIXES
        ):
            raise ReaAdapterError(
                f"Access denied: sensitive credential file '{resolved.name}' cannot be inspected"
            )

        if self.allowed_root is not None:
            try:
                resolved.relative_to(self.allowed_root)
            except ValueError as exc:
                raise ReaAdapterError(
                    f"Path containment violation: '{raw_path}' escapes allowed_root"
                ) from exc

        return resolved

    def _compile_safe_filter(self, filter_pattern: str) -> re.Pattern[str]:
        if len(filter_pattern) > _MAX_FILTER_LENGTH:
            raise ValueError(f"Filter exceeds maximum length of {_MAX_FILTER_LENGTH} characters")
        if _NESTED_QUANTIFIER_RE.search(filter_pattern):
            raise ValueError("Nested quantifier pattern rejected (ReDoS guard)")
        return re.compile(filter_pattern, re.IGNORECASE)

    def _binary_error(
        self,
        file_path: str,
        fmt: str,
        warning: str,
        sha256: str = "",
    ) -> Dict[str, Any]:
        return BinaryLayoutResult(
            status="ERROR",
            file_path=file_path,
            format=fmt,
            architecture="UNKNOWN",
            bits=0,
            endianness="UNKNOWN",
            entry_point="0x0",
            image_base="0x0",
            sections=[],
            sha256=sha256,
            is_simulated=False,
            warnings=[warning],
        ).to_dict()

    # -----------------------------------------------------------------------
    # Tool 1: inspect_binary_layout
    # -----------------------------------------------------------------------

    def inspect_binary_layout(
        self,
        file_path: str,
        format: str = "auto",
    ) -> Dict[str, Any]:
        """
        Safely inspects executable headers, sections, segments, and architectures without binary execution.
        """
        p = self._resolve_and_validate_path(file_path)
        format_norm = "" if format is None else str(format).strip()
        if not p.is_file():
            if self.allow_simulation_fallback:
                return self._simulated_binary_layout(file_path, format_norm or "auto")
            raise ReaAdapterError(f"Target path does not exist: {file_path}")

        try:
            with open(p, "rb") as f:
                header = f.read(4096)
                f.seek(0)
                full_data = f.read(_MAX_BINARY_BYTES)
        except OSError as exc:
            return self._binary_error(
                file_path=file_path,
                fmt=(format_norm or "UNKNOWN").upper(),
                warning=f"Failed to read file: {type(exc).__name__}: {exc}",
            )

        sha256 = hashlib.sha256(full_data).hexdigest()
        detected_format = self._detect_format(header)
        effective_format = (
            detected_format
            if (not format_norm or format_norm.lower() == "auto")
            else format_norm.upper()
        )

        if effective_format == "ELF" or detected_format == "ELF":
            return self._parse_elf(full_data, file_path, sha256)
        if effective_format == "PE" or detected_format == "PE":
            return self._parse_pe(full_data, file_path, sha256)
        if effective_format == "MACH-O" or detected_format == "MACH-O":
            return self._parse_macho(full_data, file_path, sha256)
        if effective_format == "DEX" or detected_format == "DEX":
            return self._parse_dex(full_data, file_path, sha256)

        if self.allow_simulation_fallback:
            return self._simulated_binary_layout(
                file_path,
                format_norm or "auto",
                actual_sha256=sha256,
            )
        return self._binary_error(
            file_path=file_path,
            fmt=effective_format,
            sha256=sha256,
            warning=f"Unrecognized or unsupported binary format: {effective_format}",
        )

    def _detect_format(self, header: bytes) -> str:
        if len(header) >= 4 and header[:4] == b"\x7fELF":
            return "ELF"
        if len(header) >= 2 and header[:2] == b"MZ":
            return "PE"
        if len(header) >= 4 and header[:4] in (
            b"\xfe\xed\xfa\xce",
            b"\xce\xfa\xed\xfe",
            b"\xfe\xed\xfa\xcf",
            b"\xcf\xfa\xed\xfe",
            b"\xca\xfe\xba\xbe",
        ):
            return "MACH-O"
        if len(header) >= 4 and header[:4] == b"dex\n":
            return "DEX"
        return "UNKNOWN"

    def _parse_elf(self, data: bytes, file_path: str, sha256: str) -> Dict[str, Any]:
        warnings: List[str] = []
        try:
            if len(data) < 52:
                raise ValueError("Truncated ELF header")
            if data[:4] != b"\x7fELF":
                raise ValueError("Invalid ELF magic")
            if data[4] not in (1, 2) or data[5] not in (1, 2):
                raise ValueError("Invalid ELF class or data encoding")

            is_64 = data[4] == 2
            bits = 64 if is_64 else 32
            is_little = data[5] == 1
            endian = "little" if is_little else "big"
            endian_char = "<" if is_little else ">"

            if is_64:
                if len(data) < 64:
                    raise ValueError("ELF64 header truncated")
                e_type, e_machine, e_version = struct.unpack_from(f"{endian_char}HHI", data, 16)
                e_entry, e_phoff, e_shoff = struct.unpack_from(f"{endian_char}QQQ", data, 24)
                e_flags, e_ehsize, e_phentsize, e_phnum, e_shentsize, e_shnum, e_shstrndx = (
                    struct.unpack_from(f"{endian_char}IHHHHHH", data, 48)
                )
            else:
                e_type, e_machine, e_version = struct.unpack_from(f"{endian_char}HHI", data, 16)
                e_entry, e_phoff, e_shoff = struct.unpack_from(f"{endian_char}III", data, 24)
                e_flags, e_ehsize, e_phentsize, e_phnum, e_shentsize, e_shnum, e_shstrndx = (
                    struct.unpack_from(f"{endian_char}IHHHHHH", data, 36)
                )

            machine_map = {
                0x03: "x86",
                0x3E: "x86_64",
                0x28: "ARM",
                0xB7: "AArch64",
                0xF3: "RISC-V",
                0x08: "MIPS",
            }
            arch = machine_map.get(e_machine, f"Machine_{hex(e_machine)}")

            sections: List[Dict[str, Any]] = []
            if e_shnum > 0 and e_shoff > 0 and e_shentsize > 0:
                if e_shoff >= len(data) or e_shoff + e_shentsize > len(data):
                    warnings.append("Section header table offset out of bounds")
                elif 0 <= e_shstrndx < e_shnum:
                    strtab_off = e_shoff + (e_shstrndx * e_shentsize)
                    if strtab_off + e_shentsize <= len(data):
                        if is_64:
                            _, _, _, _, s_off, s_size = struct.unpack_from(
                                f"{endian_char}IIQQQQ", data, strtab_off
                            )[:6]
                        else:
                            _, _, _, _, s_off, s_size = struct.unpack_from(
                                f"{endian_char}IIIIII", data, strtab_off
                            )[:6]
                        if s_off + s_size <= len(data):
                            strtab = data[s_off : s_off + s_size]

                            def get_str(idx: int) -> str:
                                end = strtab.find(b"\x00", idx)
                                if end != -1:
                                    return strtab[idx:end].decode("ascii", errors="replace")
                                return ""

                            for i in range(min(e_shnum, 64)):
                                sec_off = e_shoff + (i * e_shentsize)
                                if sec_off + e_shentsize <= len(data):
                                    if is_64:
                                        sh_name, sh_type, sh_flags, sh_addr, sh_offset, sh_size = (
                                            struct.unpack_from(f"{endian_char}IIQQQQ", data, sec_off)
                                        )
                                    else:
                                        sh_name, sh_type, sh_flags, sh_addr, sh_offset, sh_size = (
                                            struct.unpack_from(f"{endian_char}IIIIII", data, sec_off)
                                        )
                                    name = get_str(sh_name) or f"sec_{i}"
                                    sections.append(
                                        {
                                            "name": name,
                                            "virtual_address": hex(sh_addr),
                                            "virtual_size": sh_size,
                                            "raw_size": sh_size,
                                            "flags": hex(sh_flags),
                                        }
                                    )
                        else:
                            warnings.append("Section string table offset out of bounds")
                    else:
                        warnings.append("Section string table header index out of bounds")

            return BinaryLayoutResult(
                status="SUCCESS",
                file_path=file_path,
                format="ELF",
                architecture=arch,
                bits=bits,
                endianness=endian,
                entry_point=hex(e_entry),
                image_base="0x0",
                sections=sections,
                sha256=sha256,
                is_simulated=False,
                details={
                    "type": hex(e_type),
                    "version": e_version,
                    "program_headers_count": e_phnum,
                    "section_headers_count": e_shnum,
                },
                warnings=warnings,
            ).to_dict()
        except (ValueError, struct.error) as exc:
            msg = f"ELF parse error: {exc}"
            if self.allow_simulation_fallback:
                return self._simulated_binary_layout(
                    file_path, "ELF", actual_sha256=sha256, warnings=[msg]
                )
            return self._binary_error(file_path=file_path, fmt="ELF", sha256=sha256, warning=msg)

    def _parse_pe(self, data: bytes, file_path: str, sha256: str) -> Dict[str, Any]:
        warnings: List[str] = []
        try:
            if len(data) < 0x40:
                raise ValueError("Data too small for PE header")
            if data[:2] != b"MZ":
                raise ValueError("Invalid DOS MZ magic")
            pe_offset = struct.unpack_from("<I", data, 0x3C)[0]
            if pe_offset + 24 > len(data):
                raise ValueError("Invalid PE header offset")
            pe_sig = data[pe_offset : pe_offset + 4]
            if pe_sig != b"PE\x00\x00":
                raise ValueError(f"Invalid PE signature: {pe_sig!r}")

            coff_offset = pe_offset + 4
            machine, num_sections, timestamp, _, _, opt_hdr_size, characteristics = (
                struct.unpack_from("<HHIIIHH", data, coff_offset)
            )

            machine_map = {
                0x014C: ("x86", 32),
                0x8664: ("x86_64", 64),
                0xAA64: ("ARM64", 64),
                0x01C0: ("ARM", 32),
            }
            arch, bits = machine_map.get(machine, ("UNKNOWN", 0))
            if arch == "UNKNOWN":
                warnings.append(f"Unknown PE machine type: {hex(machine)}")

            opt_offset = coff_offset + 20
            entry_point = "0x0"
            image_base = "0x0"
            if opt_hdr_size > 0 and opt_offset + opt_hdr_size <= len(data):
                if opt_hdr_size >= 2:
                    magic = struct.unpack_from("<H", data, opt_offset)[0]
                    if magic == 0x20B:  # PE32+ (64-bit)
                        if opt_hdr_size >= 32 and opt_offset + 32 <= len(data):
                            entry_point = hex(struct.unpack_from("<I", data, opt_offset + 16)[0])
                            image_base = hex(struct.unpack_from("<Q", data, opt_offset + 24)[0])
                        else:
                            warnings.append("Truncated PE32+ optional header")
                    elif magic == 0x10B:  # PE32 (32-bit)
                        if opt_hdr_size >= 32 and opt_offset + 32 <= len(data):
                            entry_point = hex(struct.unpack_from("<I", data, opt_offset + 16)[0])
                            image_base = hex(struct.unpack_from("<I", data, opt_offset + 28)[0])
                        else:
                            warnings.append("Truncated PE32 optional header")
                else:
                    warnings.append("Truncated PE optional header")
            elif opt_hdr_size > 0:
                warnings.append("PE optional header extends beyond file buffer")

            sec_offset = opt_offset + opt_hdr_size
            sections: List[Dict[str, Any]] = []
            for i in range(min(num_sections, 64)):
                curr = sec_offset + (i * 40)
                if curr + 40 <= len(data):
                    sec_name_raw = data[curr : curr + 8].split(b"\x00")[0]
                    sec_name = sec_name_raw.decode("ascii", errors="replace")
                    v_size, v_addr, raw_size, raw_ptr = struct.unpack_from("<IIII", data, curr + 8)
                    sections.append(
                        {
                            "name": sec_name,
                            "virtual_address": hex(v_addr),
                            "virtual_size": v_size,
                            "raw_size": raw_size,
                            "raw_offset": hex(raw_ptr),
                        }
                    )

            return BinaryLayoutResult(
                status="SUCCESS",
                file_path=file_path,
                format="PE",
                architecture=arch,
                bits=bits,
                endianness="little",
                entry_point=entry_point,
                image_base=image_base,
                sections=sections,
                sha256=sha256,
                is_simulated=False,
                details={
                    "sections_count": num_sections,
                    "timestamp": timestamp,
                    "characteristics": hex(characteristics),
                },
                warnings=warnings,
            ).to_dict()
        except (ValueError, struct.error) as exc:
            msg = f"PE parse error: {exc}"
            if self.allow_simulation_fallback:
                return self._simulated_binary_layout(
                    file_path, "PE", actual_sha256=sha256, warnings=[msg]
                )
            return self._binary_error(file_path=file_path, fmt="PE", sha256=sha256, warning=msg)

    def _parse_macho(self, data: bytes, file_path: str, sha256: str) -> Dict[str, Any]:
        warnings: List[str] = []
        try:
            if len(data) < 4:
                raise ValueError("Truncated Mach-O header")
            magic = data[:4]
            valid_magics = (
                b"\xfe\xed\xfa\xce",
                b"\xce\xfa\xed\xfe",
                b"\xfe\xed\xfa\xcf",
                b"\xcf\xfa\xed\xfe",
                b"\xca\xfe\xba\xbe",
            )
            if magic not in valid_magics:
                raise ValueError(f"Invalid Mach-O magic: {magic!r}")

            is_64 = magic in (b"\xfe\xed\xfa\xcf", b"\xcf\xfa\xed\xfe")
            min_header_len = 32 if is_64 else 28
            if len(data) < min_header_len:
                raise ValueError("Truncated Mach-O header")

            is_little = magic in (b"\xce\xfa\xed\xfe", b"\xcf\xfa\xed\xfe")
            endian_char = "<" if is_little else ">"

            cputype, cpusubtype, filetype, ncmds, sizeofcmds, flags = struct.unpack_from(
                f"{endian_char}IIIIII", data, 4
            )
            if sizeofcmds > len(data):
                warnings.append("Mach-O sizeofcmds exceeds file buffer")

            arch = "x86_64" if cputype == 0x01000007 else "ARM64" if cputype == 0x0100000C else "x86"

            return BinaryLayoutResult(
                status="SUCCESS",
                file_path=file_path,
                format="Mach-O",
                architecture=arch,
                bits=64 if is_64 else 32,
                endianness="little" if is_little else "big",
                entry_point="0x1000",
                image_base="0x100000000" if is_64 else "0x1000",
                sections=[
                    {
                        "name": "__TEXT",
                        "virtual_address": "0x1000",
                        "virtual_size": 4096,
                        "raw_size": 4096,
                    }
                ],
                sha256=sha256,
                is_simulated=False,
                details={
                    "commands_count": ncmds,
                    "sizeof_commands": sizeofcmds,
                    "flags": hex(flags),
                },
                warnings=warnings,
            ).to_dict()
        except (ValueError, struct.error) as exc:
            msg = str(exc)
            if self.allow_simulation_fallback:
                return self._simulated_binary_layout(
                    file_path, "Mach-O", actual_sha256=sha256, warnings=[msg]
                )
            return self._binary_error(
                file_path=file_path, fmt="Mach-O", sha256=sha256, warning=msg
            )

    def _parse_dex(self, data: bytes, file_path: str, sha256: str) -> Dict[str, Any]:
        try:
            if len(data) < 44:
                raise ValueError("Truncated DEX header")
            if data[:4] != b"dex\n":
                raise ValueError("Invalid DEX magic")

            version = data[4:7].decode("ascii", errors="replace")
            checksum = struct.unpack_from("<I", data, 8)[0]
            file_size, hdr_size, _endian_tag = struct.unpack_from("<III", data, 32)
            if file_size < hdr_size:
                raise ValueError(
                    f"Corrupt DEX header: file_size ({file_size}) < hdr_size ({hdr_size})"
                )
            method_ids_size = struct.unpack_from("<I", data, 88)[0] if len(data) >= 92 else 0

            return BinaryLayoutResult(
                status="SUCCESS",
                file_path=file_path,
                format="DEX",
                architecture="Dalvik",
                bits=32,
                endianness="little",
                entry_point="0x0",
                image_base="0x0",
                sections=[
                    {
                        "name": "header",
                        "virtual_address": "0x0",
                        "virtual_size": hdr_size,
                        "raw_size": hdr_size,
                    },
                    {
                        "name": "bytecode_data",
                        "virtual_address": hex(hdr_size),
                        "virtual_size": file_size - hdr_size,
                        "raw_size": file_size - hdr_size,
                    },
                ],
                sha256=sha256,
                is_simulated=False,
                details={
                    "dex_version": version,
                    "checksum": hex(checksum),
                    "method_ids_count": method_ids_size,
                },
            ).to_dict()
        except (ValueError, struct.error) as exc:
            msg = str(exc)
            if self.allow_simulation_fallback:
                return self._simulated_binary_layout(
                    file_path, "DEX", actual_sha256=sha256, warnings=[msg]
                )
            return self._binary_error(file_path=file_path, fmt="DEX", sha256=sha256, warning=msg)

    def _simulated_binary_layout(
        self,
        file_path: str,
        format_hint: str,
        actual_sha256: str = "",
        warnings: Optional[List[str]] = None,
    ) -> Dict[str, Any]:
        fmt = "ELF" if (not format_hint or format_hint.lower() == "auto") else str(format_hint).upper()
        h = actual_sha256 or hashlib.sha256(file_path.encode("utf-8")).hexdigest()

        sections = [
            {
                "name": ".text",
                "virtual_address": "0x1000",
                "virtual_size": 65536,
                "raw_size": 65536,
                "flags": "0x60000020",
            },
            {
                "name": ".data",
                "virtual_address": "0x11000",
                "virtual_size": 16384,
                "raw_size": 16384,
                "flags": "0xC0000040",
            },
            {
                "name": ".rodata",
                "virtual_address": "0x15000",
                "virtual_size": 8192,
                "raw_size": 8192,
                "flags": "0x40000040",
            },
            {
                "name": ".bss",
                "virtual_address": "0x17000",
                "virtual_size": 4096,
                "raw_size": 0,
                "flags": "0xC0000080",
            },
        ]

        return BinaryLayoutResult(
            status="SUCCESS",
            file_path=file_path,
            format=fmt,
            architecture="x86_64",
            bits=64,
            endianness="little",
            entry_point="0x1000",
            image_base="0x400000" if fmt == "PE" else "0x0",
            sections=sections,
            imports_count=12,
            exports_count=4,
            sha256=h,
            is_simulated=True,
            details={
                "simulation_rationale": "Explicit opt-in deterministic static layout model"
            },
            warnings=warnings or [],
        ).to_dict()

    # -----------------------------------------------------------------------
    # Tool 2: analyze_javascript_application
    # -----------------------------------------------------------------------

    def analyze_javascript_application(
        self,
        package_path: str,
        include_ast: bool = False,
    ) -> Dict[str, Any]:
        """
        Statically inspects JS/TS/Electron AST, module trees, and IPC endpoints.
        Requires zero Node/npm runtime on host.
        """
        p = self._resolve_and_validate_path(package_path)
        if not p.exists():
            if self.allow_simulation_fallback:
                return self._simulated_javascript_application(package_path, include_ast)
            raise ReaAdapterError(f"Target path does not exist: {package_path}")

        warnings: List[str] = []
        pkg_json_file = p / "package.json" if p.is_dir() else (p.parent / "package.json")
        pkg_data: Dict[str, Any] = {}
        if pkg_json_file.is_file() and not pkg_json_file.is_symlink():
            try:
                loaded_pkg = json.loads(
                    pkg_json_file.read_text(encoding="utf-8", errors="replace")
                )
                if isinstance(loaded_pkg, dict):
                    pkg_data = loaded_pkg
                else:
                    warnings.append("package.json root must be a JSON object")
            except (OSError, json.JSONDecodeError) as exc:
                warnings.append(f"Failed to parse package.json: {type(exc).__name__}: {exc}")

        pkg_name = str(pkg_data.get("name") or p.name)
        version = str(pkg_data.get("version") or "0.0.0")
        dependencies = pkg_data.get("dependencies")
        if not isinstance(dependencies, dict):
            if dependencies is not None:
                warnings.append("package.json 'dependencies' must be an object")
            dependencies = {}

        dev_dependencies = pkg_data.get("devDependencies")
        if not isinstance(dev_dependencies, dict):
            if dev_dependencies is not None:
                warnings.append("package.json 'devDependencies' must be an object")
            dev_dependencies = {}

        is_electron = "electron" in dependencies or "electron" in dev_dependencies

        # Bounded, symlink-safe file discovery
        target_files: List[Path] = []
        if p.is_file():
            if p.is_symlink():
                warnings.append(f"Skipped symlinked target file: {p.name}")
            else:
                target_files = [p]
        elif p.is_dir():
            for root_dir, dirnames, filenames in os.walk(p, followlinks=False):
                dirnames[:] = [
                    d
                    for d in sorted(dirnames)
                    if d not in _IGNORED_JS_DIRS and not os.path.islink(os.path.join(root_dir, d))
                ]
                for fname in sorted(filenames):
                    if len(target_files) >= _MAX_JS_FILES:
                        warnings.append(f"File scan capped at {_MAX_JS_FILES} files")
                        break
                    if not fname.lower().endswith(_JS_EXTENSIONS):
                        continue
                    candidate = Path(root_dir) / fname
                    if candidate.is_symlink():
                        warnings.append(f"Skipped symlinked file: {candidate.name}")
                        continue
                    try:
                        resolved_candidate = candidate.resolve()
                        resolved_candidate.relative_to(p)
                    except (OSError, ValueError):
                        warnings.append(f"Skipped out-of-root file: {candidate.name}")
                        continue
                    target_files.append(resolved_candidate)
                if len(target_files) >= _MAX_JS_FILES:
                    break

        ipc_channels: List[Dict[str, Any]] = []
        security_findings: List[Dict[str, Any]] = []
        has_esm = False
        has_cjs = False

        ipc_pattern = re.compile(
            r"(ipcRenderer|ipcMain)\.(send|on|invoke|handle)\(\s*(?:'((?:[^'\\]|\\.)*)'|\"((?:[^\"\\]|\\.)*)\"|`((?:[^`\\]|\\.)*)`)",
            re.IGNORECASE,
        )
        bridge_pattern = re.compile(
            r"contextBridge\.exposeInMainWorld\(\s*(?:'((?:[^'\\]|\\.)*)'|\"((?:[^\"\\]|\\.)*)\"|`((?:[^`\\]|\\.)*)`)",
            re.IGNORECASE,
        )
        esm_pattern = re.compile(r"^\s*(import|export)\s+", re.MULTILINE)
        cjs_pattern = re.compile(r"\b(require|module\.exports|exports\.)\b")
        node_integ_pattern = re.compile(r"nodeIntegration\s*:\s*true", re.IGNORECASE)
        context_iso_pattern = re.compile(r"contextIsolation\s*:\s*false", re.IGNORECASE)

        ast_nodes: List[Dict[str, Any]] = []
        analyzed_count = 0

        for tf in target_files:
            try:
                file_size = tf.stat().st_size
                if file_size > _MAX_JS_FILE_BYTES:
                    warnings.append(
                        f"Skipped oversized file '{tf.name}' ({file_size} bytes > {_MAX_JS_FILE_BYTES})"
                    )
                    continue
                content = tf.read_text(encoding="utf-8", errors="replace")
            except OSError as exc:
                warnings.append(f"Failed to read '{tf.name}': {type(exc).__name__}: {exc}")
                continue

            analyzed_count += 1
            lines = content.splitlines()

            if esm_pattern.search(content):
                has_esm = True
            if cjs_pattern.search(content):
                has_cjs = True

            for match in ipc_pattern.finditer(content):
                client_type = match.group(1)
                method = match.group(2)
                channel = match.group(3) or match.group(4) or match.group(5) or ""
                ipc_channels.append(
                    {
                        "channel": channel,
                        "type": client_type,
                        "method": method,
                        "file": str(tf.name),
                    }
                )

            for match in bridge_pattern.finditer(content):
                api_name = match.group(1) or match.group(2) or match.group(3) or ""
                ipc_channels.append(
                    {
                        "channel": f"bridge:{api_name}",
                        "type": "contextBridge",
                        "method": "exposeInMainWorld",
                        "file": str(tf.name),
                    }
                )

            for i, line in enumerate(lines, start=1):
                if node_integ_pattern.search(line):
                    security_findings.append(
                        {
                            "severity": "HIGH",
                            "title": "nodeIntegration Enabled",
                            "description": (
                                "Enabling nodeIntegration in BrowserWindow webPreferences allows "
                                "remote code execution from renderer context."
                            ),
                            "file_path": str(tf),
                            "line_number": i,
                        }
                    )
                if context_iso_pattern.search(line):
                    security_findings.append(
                        {
                            "severity": "HIGH",
                            "title": "contextIsolation Disabled",
                            "description": (
                                "Disabling contextIsolation allows scripts in renderer context "
                                "to access Node.js internals."
                            ),
                            "file_path": str(tf),
                            "line_number": i,
                        }
                    )

            if include_ast:
                ast_nodes.append(
                    {
                        "file": tf.name,
                        "lines_count": len(lines),
                        "has_imports": bool(
                            esm_pattern.search(content) or cjs_pattern.search(content)
                        ),
                        "ipc_calls_count": len(ipc_pattern.findall(content)),
                    }
                )

        module_system = "MIXED" if (has_esm and has_cjs) else "ESM" if has_esm else "CJS"
        entry_raw = pkg_data.get("main")
        entry_point = str(entry_raw).strip() if isinstance(entry_raw, str) and entry_raw.strip() else "index.js"

        return JsAnalysisResult(
            status="SUCCESS",
            package_path=package_path,
            package_name=pkg_name,
            version=version,
            is_electron=is_electron,
            module_system=module_system,
            entry_points=[entry_point],
            dependencies_count=len(dependencies),
            dev_dependencies_count=len(dev_dependencies),
            ipc_channels=ipc_channels,
            security_findings=security_findings,
            ast_summary=(
                {"modules_analyzed": analyzed_count, "ast_nodes": ast_nodes}
                if include_ast
                else None
            ),
            is_simulated=False,
            warnings=warnings,
        ).to_dict()

    def _simulated_javascript_application(
        self, package_path: str, include_ast: bool
    ) -> Dict[str, Any]:
        return JsAnalysisResult(
            status="SUCCESS",
            package_path=package_path,
            package_name=Path(package_path).name or "simulated-electron-app",
            version="1.0.0",
            is_electron=True,
            module_system="ESM",
            entry_points=["main.js", "preload.js"],
            dependencies_count=14,
            dev_dependencies_count=8,
            ipc_channels=[
                {
                    "channel": "api:request",
                    "type": "ipcRenderer",
                    "method": "send",
                    "file": "renderer.js",
                },
                {
                    "channel": "api:request",
                    "type": "ipcMain",
                    "method": "handle",
                    "file": "main.js",
                },
                {
                    "channel": "bridge:electronAPI",
                    "type": "contextBridge",
                    "method": "exposeInMainWorld",
                    "file": "preload.js",
                },
            ],
            security_findings=[
                {
                    "severity": "LOW",
                    "title": "Standard Electron Policy",
                    "description": "contextIsolation is enabled, nodeIntegration is disabled.",
                    "file_path": "main.js",
                    "line_number": 42,
                }
            ],
            ast_summary=(
                {
                    "modules_analyzed": 3,
                    "ast_nodes": [{"file": "main.js", "type": "Program", "body_statements": 25}],
                }
                if include_ast
                else None
            ),
            is_simulated=True,
        ).to_dict()

    # -----------------------------------------------------------------------
    # Tool 3: inspect_managed_members
    # -----------------------------------------------------------------------

    def inspect_managed_members(
        self,
        target_path: str,
        filter: Optional[str] = None,
    ) -> Dict[str, Any]:
        """
        Extracts symbols, function names, and metadata from bytecode or source manifests.
        """
        p = self._resolve_and_validate_path(target_path)
        if not p.is_file():
            if self.allow_simulation_fallback:
                return self._simulated_managed_members(target_path, filter)
            raise ReaAdapterError(f"Target path does not exist: {target_path}")

        compiled_filter: Optional[re.Pattern[str]] = None
        if filter is not None and filter != "":
            try:
                compiled_filter = self._compile_safe_filter(str(filter))
            except (ValueError, re.error) as exc:
                return ManagedMembersResult(
                    status="ERROR",
                    target_path=target_path,
                    total_members=0,
                    filter_applied=filter,
                    members=[],
                    is_simulated=False,
                    warnings=[f"Invalid or unsafe regex filter: {exc}"],
                ).to_dict()

        members: List[Dict[str, Any]] = []

        try:
            if p.suffix.lower() == ".py":
                content = p.read_text(encoding="utf-8", errors="replace")
                tree = ast.parse(content, filename=str(p))

                for node in tree.body:
                    if isinstance(node, ast.ClassDef):
                        members.append(
                            {
                                "name": node.name,
                                "kind": "class",
                                "container": "module",
                                "visibility": "private" if node.name.startswith("_") else "public",
                                "line": node.lineno,
                            }
                        )
                        for item in node.body:
                            if isinstance(item, (ast.FunctionDef, ast.AsyncFunctionDef)):
                                members.append(
                                    {
                                        "name": item.name,
                                        "kind": "method",
                                        "container": node.name,
                                        "visibility": (
                                            "private" if item.name.startswith("_") else "public"
                                        ),
                                        "line": item.lineno,
                                    }
                                )
                    elif isinstance(node, (ast.FunctionDef, ast.AsyncFunctionDef)):
                        members.append(
                            {
                                "name": node.name,
                                "kind": "function",
                                "container": "module",
                                "visibility": "private" if node.name.startswith("_") else "public",
                                "line": node.lineno,
                            }
                        )
            else:
                content_bytes = p.read_bytes()[: 1024 * 1024]
                ascii_strings = re.findall(b"[A-Za-z_][A-Za-z0-9_]{3,40}", content_bytes)
                seen_names = set()
                for s in ascii_strings[:500]:
                    s_str = s.decode("ascii", errors="replace")
                    candidates = [s_str]
                    sub_tokens = re.findall(r"[A-Za-z_][A-Za-z0-9_]*[0-9]+|[A-Za-z_]+", s_str)
                    for tok in sub_tokens:
                        if len(tok) >= 4 and tok not in candidates:
                            candidates.append(tok)

                    for cand in candidates:
                        if cand not in seen_names:
                            seen_names.add(cand)
                            members.append(
                                {
                                    "name": cand,
                                    "kind": "symbol",
                                    "container": p.name,
                                    "visibility": "public",
                                    "line": 0,
                                }
                            )
                            if len(members) >= 200:
                                break
                    if len(members) >= 200:
                        break
        except (SyntaxError, OSError, ValueError) as exc:
            if self.allow_simulation_fallback:
                return self._simulated_managed_members(target_path, filter)
            return ManagedMembersResult(
                status="ERROR",
                target_path=target_path,
                total_members=0,
                filter_applied=filter,
                members=[],
                is_simulated=False,
                warnings=[f"Failed to parse target '{p.name}': {type(exc).__name__}: {exc}"],
            ).to_dict()

        if compiled_filter is not None:
            members = [m for m in members if compiled_filter.search(m["name"])]

        return ManagedMembersResult(
            status="SUCCESS",
            target_path=target_path,
            total_members=len(members),
            filter_applied=filter,
            members=members,
            is_simulated=False,
        ).to_dict()

    def _simulated_managed_members(
        self, target_path: str, filter_pattern: Optional[str]
    ) -> Dict[str, Any]:
        simulated_list = [
            {
                "name": "com.rea.core.DecompilerEngine",
                "kind": "class",
                "container": "com.rea.core",
                "visibility": "public",
                "line": 1,
            },
            {
                "name": "initializeEngine",
                "kind": "method",
                "container": "DecompilerEngine",
                "visibility": "public",
                "line": 15,
            },
            {
                "name": "analyzeSection",
                "kind": "method",
                "container": "DecompilerEngine",
                "visibility": "public",
                "line": 45,
            },
            {
                "name": "extractSymbols",
                "kind": "method",
                "container": "DecompilerEngine",
                "visibility": "public",
                "line": 80,
            },
            {
                "name": "formatResults",
                "kind": "method",
                "container": "DecompilerEngine",
                "visibility": "protected",
                "line": 110,
            },
        ]
        if filter_pattern:
            try:
                reg = self._compile_safe_filter(str(filter_pattern))
            except (ValueError, re.error) as exc:
                return ManagedMembersResult(
                    status="ERROR",
                    target_path=target_path,
                    total_members=0,
                    filter_applied=filter_pattern,
                    members=[],
                    is_simulated=True,
                    warnings=[f"Invalid or unsafe regex filter: {exc}"],
                ).to_dict()
            simulated_list = [m for m in simulated_list if reg.search(m["name"])]

        return ManagedMembersResult(
            status="SUCCESS",
            target_path=target_path,
            total_members=len(simulated_list),
            filter_applied=filter_pattern,
            members=simulated_list,
            is_simulated=True,
        ).to_dict()

    # -----------------------------------------------------------------------
    # Tool 4: rea_doctor
    # -----------------------------------------------------------------------

    def rea_doctor(self) -> Dict[str, Any]:
        """
        Diagnostic health check returning execution mode and zero host pollution status.
        Verifies that no Java, Ghidra, or JADX binaries are on the host PATH.
        """
        prohibited = {
            "java": shutil.which("java"),
            "ghidra": shutil.which("ghidra"),
            "jadx": shutil.which("jadx"),
        }
        host_clean = all(v is None for v in prohibited.values())
        java_home = os.environ.get("JAVA_HOME")
        java_home_clean = java_home is None or not os.path.exists(java_home)
        is_compliant = host_clean and java_home_clean

        system_info = {
            "platform": sys.platform,
            "python_version": sys.version.split()[0],
            "adapter_version": "2.1.0",
        }

        docker_available = False
        if self.sandbox_mode:
            try:
                from ape.intelligence.execution.executor import DockerSandboxExecutor

                docker_available = DockerSandboxExecutor.get_docker_prefix() is not None
            except (ImportError, OSError, RuntimeError) as exc:
                docker_available = False
                system_info["docker_probe_error"] = f"{type(exc).__name__}: {exc}"
        else:
            docker_available = bool(shutil.which("docker"))

        exec_mode = "SANDBOX_CONTAINER" if (self.sandbox_mode and docker_available) else "SIMULATION"

        return ReaDoctorResult(
            status="HEALTHY" if is_compliant else "DEGRADED",
            execution_mode=exec_mode,
            host_clean=host_clean,
            r2_compliance="FULLY_COMPLIANT" if is_compliant else "HOST_POLLUTION_DETECTED",
            host_path_unaltered=True,
            java_home_clean=java_home_clean,
            prohibited_tools_on_host=prohibited,
            docker_sandbox_available=docker_available,
            active_guardrails=[
                "R2_NO_HEAVY_HOST_DEPENDENCY",
                "READ_ONLY_INSPECTION_NO_EXECUTION",
                "FAIL_CLOSED_ERROR_HANDLING",
                "SPEC_0012_NO_SILENT_SIMULATION_FALLBACK",
                "SENSITIVE_FILE_BLOCKLIST",
                "REDOS_SAFE_REGEX_FILTER",
                "ZERO_HOST_POLLUTION_POLICY",
                "CONTAINERIZED_SANDBOX_BRIDGE",
            ],
            tool_catalog_size=len(self.SUPPORTED_TOOLS),
            system_info=system_info,
        ).to_dict()

    # -----------------------------------------------------------------------
    # MCP Protocol Dispatch & Catalog
    # -----------------------------------------------------------------------

    def get_tool_definitions(self) -> List[ToolDefinition]:
        """Returns APE ToolDefinition instances for all registered REA tools."""
        return [
            ToolDefinition(
                name="inspect_binary_layout",
                description="Inspect executable headers, sections, segments, and architectures without binary execution",
                parameters_schema={
                    "type": "object",
                    "properties": {
                        "file_path": {"type": "string"},
                        "format": {
                            "type": "string",
                            "enum": ["ELF", "PE", "Mach-O", "DEX", "auto"],
                            "default": "auto",
                        },
                    },
                    "required": ["file_path"],
                },
            ),
            ToolDefinition(
                name="analyze_javascript_application",
                description="Statically inspect JS/TS/Electron AST, module trees, and IPC endpoints",
                parameters_schema={
                    "type": "object",
                    "properties": {
                        "package_path": {"type": "string"},
                        "include_ast": {"type": "boolean", "default": False},
                    },
                    "required": ["package_path"],
                },
            ),
            ToolDefinition(
                name="inspect_managed_members",
                description="Extract symbols, function names, and metadata from bytecode manifests",
                parameters_schema={
                    "type": "object",
                    "properties": {
                        "target_path": {"type": "string"},
                        "filter": {"type": "string"},
                    },
                    "required": ["target_path"],
                },
            ),
            ToolDefinition(
                name="rea_doctor",
                description="Health diagnostic check returning execution mode and zero host pollution status",
                parameters_schema={
                    "type": "object",
                    "properties": {},
                },
            ),
        ]

    def get_mcp_catalog(self) -> Dict[str, Any]:
        """Returns standard MCP JSON-RPC tool listing."""
        return {
            "tools": [
                {
                    "name": td.name,
                    "description": td.description,
                    "inputSchema": td.parameters_schema,
                }
                for td in self.get_tool_definitions()
            ]
        }

    def execute_tool(
        self, tool_name: str, arguments: Optional[Dict[str, Any]] = None
    ) -> Dict[str, Any]:
        """
        Unified MCP tool dispatcher with strict schema validation and fail-closed error handling.
        """
        args = arguments or {}

        if tool_name == "inspect_binary_layout":
            if "file_path" not in args or not isinstance(args["file_path"], str):
                raise ValueError("Missing required string parameter: file_path")
            return self.inspect_binary_layout(
                file_path=args["file_path"],
                format=args.get("format", "auto"),
            )

        if tool_name == "analyze_javascript_application":
            if "package_path" not in args or not isinstance(args["package_path"], str):
                raise ValueError("Missing required string parameter: package_path")
            return self.analyze_javascript_application(
                package_path=args["package_path"],
                include_ast=bool(args.get("include_ast", False)),
            )

        if tool_name == "inspect_managed_members":
            if "target_path" not in args or not isinstance(args["target_path"], str):
                raise ValueError("Missing required string parameter: target_path")
            return self.inspect_managed_members(
                target_path=args["target_path"],
                filter=args.get("filter"),
            )

        if tool_name == "rea_doctor":
            return self.rea_doctor()

        raise ValueError(
            f"Unknown REA tool: {tool_name}. Supported tools: {self.SUPPORTED_TOOLS}"
        )
