"""
Unit tests for Isolated REA (Reverse Engineer Anything) MCP Adapter.

Verifies:
1. Tool catalog definitions and MCP JSON Schema conformance.
2. ReaDoctor health checks, zero host pollution assertions, and DEGRADED detection.
3. Binary layout inspection across PE, ELF, Mach-O, and DEX formats (real parsing + fail-closed defaults).
4. JavaScript / Electron application static analysis and IPC extraction.
5. Managed member symbol extraction using genuine Python AST parsing and filter support.
6. Explicit opt-in simulation mode (`allow_simulation_fallback=True`).
7. Unified execute_tool dispatcher with fail-closed schema validation.
"""

import json
import shutil
import struct
import tempfile
from pathlib import Path

import pytest

from ape.capabilities.rea_adapter import ReaAdapterError, ReaMcpAdapter
from ape.capabilities.tools import ToolDefinition

# ==============================================================================
# Helper Functions: Synthetic Binary Generators
# ==============================================================================


def create_synthetic_elf64(entry_point: int = 0x401000) -> bytes:
    """Creates a minimal valid ELF64 header with x86_64 machine type."""
    e_ident = b"\x7fELF\x02\x01\x01\x00" + (b"\x00" * 8)
    e_type = 2  # ET_EXEC
    e_machine = 0x3E  # EM_X86_64
    e_version = 1  # EV_CURRENT
    e_entry = entry_point
    e_phoff = 64
    e_shoff = 0
    e_flags = 0
    e_ehsize = 64
    e_phentsize = 56
    e_phnum = 1
    e_shentsize = 64
    e_shnum = 0
    e_shstrndx = 0

    header = struct.pack(
        "<16sHHIQQQIHHHHHH",
        e_ident,
        e_type,
        e_machine,
        e_version,
        e_entry,
        e_phoff,
        e_shoff,
        e_flags,
        e_ehsize,
        e_phentsize,
        e_phnum,
        e_shentsize,
        e_shnum,
        e_shstrndx,
    )
    p_header = struct.pack("<IIQQQQQQ", 1, 5, 0, 0x400000, 0x400000, 1024, 1024, 0x1000)
    return header + p_header


def create_synthetic_pe64() -> bytes:
    """Creates a minimal valid PE32+ (64-bit) binary with MZ and COFF headers and sections."""
    dos_header = bytearray(b"MZ" + (b"\x00" * 0x3A))
    pe_offset = 0x80
    dos_header[0x3C:0x40] = struct.pack("<I", pe_offset)

    pad_to_pe = bytes(pe_offset - len(dos_header))
    pe_sig = b"PE\x00\x00"

    machine = 0x8664  # AMD64
    num_sections = 2
    timestamp = 1700000000
    sym_ptr = 0
    sym_num = 0
    opt_size = 240  # Standard PE32+ optional header size
    characteristics = 0x0022  # EXECUTABLE_IMAGE | LARGE_ADDRESS_AWARE

    coff_header = struct.pack(
        "<HHIIIHH", machine, num_sections, timestamp, sym_ptr, sym_num, opt_size, characteristics
    )

    opt_header = bytearray(opt_size)
    struct.pack_into("<H", opt_header, 0, 0x20B)  # Magic: PE32+
    struct.pack_into("<I", opt_header, 16, 0x1000)  # EntryPoint RVA
    struct.pack_into("<Q", opt_header, 24, 0x140000000)  # ImageBase

    sec1 = struct.pack(
        "<8sIIIIIIHHI", b".text\x00\x00\x00", 0x1000, 0x1000, 0x1000, 0x400, 0, 0, 0, 0, 0x60000020
    )
    sec2 = struct.pack(
        "<8sIIIIIIHHI", b".rdata\x00\x00", 0x800, 0x2000, 0x800, 0x1400, 0, 0, 0, 0, 0x40000040
    )

    return bytes(dos_header) + pad_to_pe + pe_sig + coff_header + bytes(opt_header) + sec1 + sec2


def create_synthetic_macho64() -> bytes:
    """Creates a minimal valid Mach-O 64-bit header."""
    magic = b"\xcf\xfa\xed\xfe"  # MH_CIGAM_64 (64-bit little endian)
    cputype = 0x01000007  # CPU_TYPE_X86_64
    cpusubtype = 3
    filetype = 2  # MH_EXECUTE
    ncmds = 1
    sizeofcmds = 64
    flags = 0x00200085
    reserved = 0
    return magic + struct.pack("<IIIIIII", cputype, cpusubtype, filetype, ncmds, sizeofcmds, flags, reserved)


def create_synthetic_dex() -> bytes:
    """Creates a minimal valid DEX header."""
    magic = b"dex\n035\x00"
    checksum = 0x12345678
    signature = b"\xaa" * 20
    file_size = 112
    header_size = 112
    endian_tag = 0x12345678
    tail = b"\x00" * (112 - 44)
    return struct.pack("<8sI20sIII", magic, checksum, signature, file_size, header_size, endian_tag) + tail


# ==============================================================================
# Test Cases
# ==============================================================================


def test_rea_mcp_adapter_initialization_and_doctor():
    """Verifies adapter initialization, health status, and host protection invariants."""
    adapter = ReaMcpAdapter()
    doctor = adapter.rea_doctor()

    assert doctor["status"] == "HEALTHY"
    assert doctor["execution_mode"] in ("SIMULATION", "SANDBOX_CONTAINER")
    assert doctor["host_clean"] is True
    assert doctor["r2_compliance"] == "FULLY_COMPLIANT"
    assert doctor["host_path_unaltered"] is True
    assert doctor["java_home_clean"] is True
    assert doctor["prohibited_tools_on_host"]["java"] is None
    assert doctor["prohibited_tools_on_host"]["ghidra"] is None
    assert doctor["prohibited_tools_on_host"]["jadx"] is None
    assert "R2_NO_HEAVY_HOST_DEPENDENCY" in doctor["active_guardrails"]
    assert "SPEC_0012_NO_SILENT_SIMULATION_FALLBACK" in doctor["active_guardrails"]
    assert doctor["tool_catalog_size"] == 4


def test_rea_doctor_reports_degraded_when_prohibited_tool_present(monkeypatch: pytest.MonkeyPatch):
    """Verifies honest host-pollution reporting when java exists on PATH."""
    def fake_which(cmd: str):
        return "/usr/bin/java" if cmd == "java" else None

    monkeypatch.setattr(shutil, "which", fake_which)
    adapter = ReaMcpAdapter()
    doctor = adapter.rea_doctor()

    assert doctor["host_clean"] is False
    assert doctor["status"] == "DEGRADED"
    assert doctor["r2_compliance"] == "HOST_POLLUTION_DETECTED"
    assert doctor["prohibited_tools_on_host"]["java"] == "/usr/bin/java"


def test_tool_definitions_and_mcp_catalog():
    """Verifies that tool definitions adhere to the MCP JSON Schema contracts."""
    adapter = ReaMcpAdapter()
    tool_defs = adapter.get_tool_definitions()

    assert len(tool_defs) == 4
    names = {td.name for td in tool_defs}
    expected = {
        "inspect_binary_layout",
        "analyze_javascript_application",
        "inspect_managed_members",
        "rea_doctor",
    }
    assert names == expected

    for td in tool_defs:
        assert isinstance(td, ToolDefinition)
        assert td.name
        assert td.description
        assert "type" in td.parameters_schema

    catalog = adapter.get_mcp_catalog()
    assert "tools" in catalog
    assert len(catalog["tools"]) == 4
    for t in catalog["tools"]:
        assert "name" in t
        assert "inputSchema" in t


def test_inspect_binary_layout_elf_real():
    """Tests genuine ELF64 binary parsing without external tools."""
    elf_bytes = create_synthetic_elf64(entry_point=0x401050)

    with tempfile.NamedTemporaryFile(suffix=".elf", delete=False) as tf:
        tf.write(elf_bytes)
        tf_path = tf.name

    try:
        adapter = ReaMcpAdapter()
        res = adapter.inspect_binary_layout(file_path=tf_path, format="auto")

        assert res["status"] == "SUCCESS"
        assert res["format"] == "ELF"
        assert res["architecture"] == "x86_64"
        assert res["bits"] == 64
        assert res["endianness"] == "little"
        assert res["entry_point"] == hex(0x401050)
        assert res["is_simulated"] is False
        assert len(res["sha256"]) == 64
    finally:
        Path(tf_path).unlink(missing_ok=True)


def test_inspect_binary_layout_pe_real():
    """Tests genuine PE64 binary parsing without external tools."""
    pe_bytes = create_synthetic_pe64()

    with tempfile.NamedTemporaryFile(suffix=".exe", delete=False) as tf:
        tf.write(pe_bytes)
        tf_path = tf.name

    try:
        adapter = ReaMcpAdapter()
        res = adapter.inspect_binary_layout(file_path=tf_path, format="PE")

        assert res["status"] == "SUCCESS"
        assert res["format"] == "PE"
        assert res["architecture"] == "x86_64"
        assert res["bits"] == 64
        assert res["endianness"] == "little"
        assert res["is_simulated"] is False
        assert len(res["sections"]) == 2
        sec_names = [s["name"] for s in res["sections"]]
        assert ".text" in sec_names
        assert ".rdata" in sec_names
    finally:
        Path(tf_path).unlink(missing_ok=True)


def test_inspect_binary_layout_macho_real():
    """Tests genuine Mach-O 64-bit binary parsing."""
    macho_bytes = create_synthetic_macho64()

    with tempfile.NamedTemporaryFile(suffix=".dylib", delete=False) as tf:
        tf.write(macho_bytes)
        tf_path = tf.name

    try:
        adapter = ReaMcpAdapter()
        res = adapter.inspect_binary_layout(file_path=tf_path, format="Mach-O")

        assert res["status"] == "SUCCESS"
        assert res["format"] == "Mach-O"
        assert res["architecture"] == "x86_64"
        assert res["bits"] == 64
        assert res["is_simulated"] is False
    finally:
        Path(tf_path).unlink(missing_ok=True)


def test_inspect_binary_layout_dex_real():
    """Tests genuine DEX header parsing."""
    dex_bytes = create_synthetic_dex()

    with tempfile.NamedTemporaryFile(suffix=".dex", delete=False) as tf:
        tf.write(dex_bytes)
        tf_path = tf.name

    try:
        adapter = ReaMcpAdapter()
        res = adapter.inspect_binary_layout(file_path=tf_path, format="DEX")

        assert res["status"] == "SUCCESS"
        assert res["format"] == "DEX"
        assert res["architecture"] == "Dalvik"
        assert res["bits"] == 32
        assert res["is_simulated"] is False
    finally:
        Path(tf_path).unlink(missing_ok=True)


def test_missing_targets_fail_closed_by_default():
    """SPEC-0012: missing paths raise ReaAdapterError instead of silent simulation."""
    adapter = ReaMcpAdapter()

    with pytest.raises(ReaAdapterError, match="Target path does not exist"):
        adapter.inspect_binary_layout(file_path="non_existent_binary.bin", format="auto")

    with pytest.raises(ReaAdapterError, match="Target path does not exist"):
        adapter.analyze_javascript_application(package_path="non_existent_folder", include_ast=True)

    with pytest.raises(ReaAdapterError, match="Target path does not exist"):
        adapter.inspect_managed_members(target_path="missing_file.dll", filter="Engine")


def test_inspect_binary_layout_opt_in_simulation_fallback():
    """Tests explicit opt-in deterministic simulation fallback when target is missing."""
    adapter = ReaMcpAdapter(allow_simulation_fallback=True)
    res = adapter.inspect_binary_layout(file_path="non_existent_binary.bin", format="auto")

    assert res["status"] == "SUCCESS"
    assert res["format"] == "ELF"
    assert res["is_simulated"] is True
    assert len(res["sections"]) >= 3
    assert res["sha256"] != ""


def test_analyze_javascript_application_real(tmp_path: Path):
    """Tests static JavaScript and Electron project analysis with IPC channel extraction."""
    pkg_dir = tmp_path / "electron_app"
    pkg_dir.mkdir()

    pkg_json = {
        "name": "sample-desktop-client",
        "version": "1.2.3",
        "main": "main.js",
        "dependencies": {
            "electron": "^28.0.0",
            "react": "^18.2.0",
        },
        "devDependencies": {
            "typescript": "^5.0.0",
        },
    }
    (pkg_dir / "package.json").write_text(json.dumps(pkg_json), encoding="utf-8")

    main_js_content = """
    const { app, BrowserWindow, ipcMain } = require('electron');

    function createWindow() {
        const win = new BrowserWindow({
            width: 800,
            height: 600,
            webPreferences: {
                nodeIntegration: true,
                contextIsolation: false
            }
        });
        win.loadFile('index.html');
    }

    ipcMain.handle('app:get-version', async () => {
        return '1.2.3';
    });
    """
    (pkg_dir / "main.js").write_text(main_js_content, encoding="utf-8")

    preload_js_content = """
    const { contextBridge, ipcRenderer } = require('electron');

    contextBridge.exposeInMainWorld('myBridgeAPI', {
        sendNotification: (msg) => ipcRenderer.send('notify:user', msg)
    });
    """
    (pkg_dir / "preload.js").write_text(preload_js_content, encoding="utf-8")

    adapter = ReaMcpAdapter()
    res = adapter.analyze_javascript_application(str(pkg_dir), include_ast=True)

    assert res["status"] == "SUCCESS"
    assert res["package_name"] == "sample-desktop-client"
    assert res["is_electron"] is True
    assert res["is_simulated"] is False
    assert res["dependencies_count"] == 2
    assert res["dev_dependencies_count"] == 1

    channels = {c["channel"] for c in res["ipc_channels"]}
    assert "app:get-version" in channels
    assert "bridge:myBridgeAPI" in channels

    titles = [sf["title"] for sf in res["security_findings"]]
    assert "nodeIntegration Enabled" in titles
    assert "contextIsolation Disabled" in titles

    assert res["ast_summary"] is not None
    assert res["ast_summary"]["modules_analyzed"] >= 2


def test_analyze_javascript_application_opt_in_simulated():
    """Tests explicit opt-in simulation fallback for JS application analysis."""
    adapter = ReaMcpAdapter(allow_simulation_fallback=True)
    res = adapter.analyze_javascript_application("non_existent_folder", include_ast=True)

    assert res["status"] == "SUCCESS"
    assert res["is_simulated"] is True
    assert res["is_electron"] is True
    assert len(res["ipc_channels"]) > 0


def test_inspect_managed_members_real_python(tmp_path: Path):
    """Tests genuine Python AST member extraction."""
    py_file = tmp_path / "sample_service.py"
    py_code = """
class OrderProcessor:
    \"\"\"Process customer orders.\"\"\"
    def __init__(self, order_id: str):
        self.order_id = order_id

    def execute_payment(self, amount: float) -> bool:
        return True

    def _internal_helper(self):
        pass

def calculate_tax(subtotal: float) -> float:
    return subtotal * 0.18
"""
    py_file.write_text(py_code, encoding="utf-8")

    adapter = ReaMcpAdapter()
    res = adapter.inspect_managed_members(str(py_file))

    assert res["status"] == "SUCCESS"
    assert res["is_simulated"] is False
    member_names = {m["name"] for m in res["members"]}
    assert "OrderProcessor" in member_names
    assert "execute_payment" in member_names
    assert "_internal_helper" in member_names
    assert "calculate_tax" in member_names

    filtered_res = adapter.inspect_managed_members(str(py_file), filter="execute_.*")
    assert filtered_res["total_members"] == 1
    assert filtered_res["members"][0]["name"] == "execute_payment"


def test_inspect_managed_members_opt_in_simulated():
    """Tests explicit opt-in simulation fallback for managed members."""
    adapter = ReaMcpAdapter(allow_simulation_fallback=True)
    res = adapter.inspect_managed_members("missing_file.dll", filter="Engine")

    assert res["status"] == "SUCCESS"
    assert res["is_simulated"] is True
    assert res["filter_applied"] == "Engine"
    assert res["total_members"] >= 1


def test_execute_tool_dispatcher():
    """Tests unified tool execution dispatcher, schema validation, and fail-closed errors."""
    adapter = ReaMcpAdapter(allow_simulation_fallback=True)

    # 1. rea_doctor
    doc_res = adapter.execute_tool("rea_doctor")
    assert doc_res["status"] == "HEALTHY"

    # 2. inspect_binary_layout (opt-in simulation)
    bin_res = adapter.execute_tool("inspect_binary_layout", {"file_path": "fake.bin", "format": "ELF"})
    assert bin_res["status"] == "SUCCESS"
    assert bin_res["is_simulated"] is True

    # 3. analyze_javascript_application (opt-in simulation)
    js_res = adapter.execute_tool("analyze_javascript_application", {"package_path": "fake_pkg"})
    assert js_res["status"] == "SUCCESS"
    assert js_res["is_simulated"] is True

    # 4. inspect_managed_members (opt-in simulation)
    mem_res = adapter.execute_tool("inspect_managed_members", {"target_path": "fake_mod.py"})
    assert mem_res["status"] == "SUCCESS"
    assert mem_res["is_simulated"] is True

    # 5. Missing required argument raises ValueError
    with pytest.raises(ValueError, match="Missing required string parameter: file_path"):
        adapter.execute_tool("inspect_binary_layout", {})

    with pytest.raises(ValueError, match="Missing required string parameter: package_path"):
        adapter.execute_tool("analyze_javascript_application", {})

    with pytest.raises(ValueError, match="Missing required string parameter: target_path"):
        adapter.execute_tool("inspect_managed_members", {})

    # 6. Unknown tool raises ValueError
    with pytest.raises(ValueError, match="Unknown REA tool"):
        adapter.execute_tool("non_existent_tool")

    # 7. Default adapter rejects missing targets via dispatcher (fail-closed)
    strict_adapter = ReaMcpAdapter()
    with pytest.raises(ReaAdapterError, match="Target path does not exist"):
        strict_adapter.execute_tool("inspect_binary_layout", {"file_path": "fake.bin", "format": "ELF"})
