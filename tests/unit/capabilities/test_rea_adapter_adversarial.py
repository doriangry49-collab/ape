"""
Empirical Adversarial Test Suite for Isolated REA (Reverse Engineer Anything) MCP Adapter.

Validates fail-closed behavior (SPEC-0012), path containment, sensitive-file blocklist,
ReDoS regex defense, memory safety, parser resilience against corrupt payloads,
AST deep-nesting stress, and strict zero-execution guarantees.
"""

import os
import struct
import time
from pathlib import Path

import pytest

from ape.capabilities.rea_adapter import ReaAdapterError, ReaMcpAdapter

# ==============================================================================
# Category 1: Truncated and Malformed Binary Payloads
# ==============================================================================


class TestAdversarialBinaryLayout:
    """Stress tests binary layout parsing with corrupted, truncated, and malicious headers."""

    @pytest.fixture
    def adapter(self) -> ReaMcpAdapter:
        return ReaMcpAdapter()

    @pytest.mark.parametrize(
        "payload,desc",
        [
            (b"", "Empty 0-byte file"),
            (b"\x7f", "1-byte partial ELF magic"),
            (b"\x7fE", "2-byte truncated ELF magic"),
            (b"\x7fELF", "4-byte ELF magic only"),
            (b"\x7fELF\x02\x01\x01\x00\x00\x00\x00\x00\x00\x00\x00", "15-byte truncated ELF header"),
            (b"\x7fELF\x02\x01\x01\x00" + b"\x00" * 43, "51-byte truncated ELF header (below 52)"),
            (b"\x7fELF\x02\x01\x01\x00" + b"\x00" * 44, "52-byte ELF (valid 32-bit len but 64-bit flag set)"),
            (b"\x7fELF\x02\x01\x01\x00" + b"\x00" * 55, "63-byte truncated ELF64 (below 64)"),
            (b"\x7fELF\x99\x99\x01\x00" + b"\x00" * 56, "64-byte ELF with invalid class/endianness bytes"),
        ],
    )
    def test_truncated_elf_payloads_fail_closed(self, adapter: ReaMcpAdapter, tmp_path: Path, payload: bytes, desc: str):
        """Ensures truncated or malformed ELF headers fail closed with status=ERROR and is_simulated=False."""
        f = tmp_path / "corrupt_elf.bin"
        f.write_bytes(payload)

        res_auto = adapter.inspect_binary_layout(str(f), format="auto")
        assert isinstance(res_auto, dict)
        assert res_auto["status"] == "ERROR"
        assert res_auto["is_simulated"] is False
        assert res_auto["sections"] == []
        assert res_auto["warnings"]

        res_elf = adapter.inspect_binary_layout(str(f), format="ELF")
        assert res_elf["status"] == "ERROR"
        assert res_elf["is_simulated"] is False

    def test_malformed_elf_corrupt_string_table_and_sections(self, adapter: ReaMcpAdapter, tmp_path: Path):
        """ELF with valid header but out-of-bounds section header table reports a warning without crashing."""
        e_ident = b"\x7fELF\x02\x01\x01\x00" + (b"\x00" * 8)
        header = struct.pack(
            "<16sHHIQQQIHHHHHH",
            e_ident,
            2,  # e_type
            0x3E,  # e_machine (x86_64)
            1,  # e_version
            0x4000,  # e_entry
            0,  # e_phoff
            0x7FFFFFFFFFFFFFFF,  # e_shoff (extreme 64-bit offset)
            0,  # e_flags
            64,  # e_ehsize
            56,  # e_phentsize
            0,  # e_phnum
            64,  # e_shentsize
            100,  # e_shnum
            50,  # e_shstrndx
        )
        f = tmp_path / "elf_oob_shoff.bin"
        f.write_bytes(header)

        res = adapter.inspect_binary_layout(str(f), format="ELF")
        assert res["status"] == "SUCCESS"
        assert res["format"] == "ELF"
        assert res["is_simulated"] is False
        assert isinstance(res["sections"], list)
        assert any("out of bounds" in w for w in res["warnings"])

    @pytest.mark.parametrize(
        "payload,desc",
        [
            (b"M", "1-byte truncated PE"),
            (b"MZ", "2-byte MZ magic only"),
            (b"MZ" + b"\x00" * 13, "15-byte truncated PE header"),
            (b"MZ" + b"\x00" * 61, "63-byte PE (below 0x40 DOS header threshold)"),
        ],
    )
    def test_truncated_pe_headers_fail_closed(self, adapter: ReaMcpAdapter, tmp_path: Path, payload: bytes, desc: str):
        """PE files with truncated DOS headers fail closed with ERROR instead of fake simulation."""
        f = tmp_path / "corrupt_pe.exe"
        f.write_bytes(payload)

        res = adapter.inspect_binary_layout(str(f), format="PE")
        assert res["status"] == "ERROR"
        assert res["is_simulated"] is False
        assert res["format"] == "PE"

    def test_pe_corrupt_offset_and_signature(self, adapter: ReaMcpAdapter, tmp_path: Path):
        """PE with DOS header where e_lfanew points outside file or has bad signature fails closed."""
        dos_hdr_oob = bytearray(b"MZ" + b"\x00" * 0x3A)
        dos_hdr_oob[0x3C:0x40] = struct.pack("<I", 0x10000000)  # 256MB offset
        f1 = tmp_path / "pe_oob_lfanew.exe"
        f1.write_bytes(bytes(dos_hdr_oob))

        res1 = adapter.inspect_binary_layout(str(f1), format="PE")
        assert res1["status"] == "ERROR"
        assert res1["is_simulated"] is False

        dos_hdr_bad_sig = bytearray(b"MZ" + b"\x00" * 0x3A)
        dos_hdr_bad_sig[0x3C:0x40] = struct.pack("<I", 0x40)
        data_bad_sig = bytes(dos_hdr_bad_sig) + b"FAIL_SIGNATURE_HERE_LONG"
        f2 = tmp_path / "pe_bad_sig.exe"
        f2.write_bytes(data_bad_sig)

        res2 = adapter.inspect_binary_layout(str(f2), format="PE")
        assert res2["status"] == "ERROR"
        assert res2["is_simulated"] is False

    def test_pe_corrupt_optional_header_and_sections(self, adapter: ReaMcpAdapter, tmp_path: Path):
        """PE with tiny optional header size (2 bytes) reports warning without crashing."""
        dos_hdr = bytearray(b"MZ" + b"\x00" * 0x3A)
        dos_hdr[0x3C:0x40] = struct.pack("<I", 0x40)
        pe_sig = b"PE\x00\x00"
        coff = struct.pack("<HHIIIHH", 0x8664, 5, 0, 0, 0, 2, 0x0022)
        tiny_opt = struct.pack("<H", 0x20B)
        f = tmp_path / "pe_truncated_opt.exe"
        f.write_bytes(bytes(dos_hdr) + pe_sig + coff + tiny_opt)

        res = adapter.inspect_binary_layout(str(f), format="PE")
        assert res["status"] == "SUCCESS"
        assert any("Truncated PE32+ optional header" in w for w in res["warnings"])

    @pytest.mark.parametrize(
        "magic",
        [
            b"\xfe\xed\xfa\xce",  # MH_MAGIC 32-bit
            b"\xce\xfa\xed\xfe",  # MH_CIGAM 32-bit
            b"\xfe\xed\xfa\xcf",  # MH_MAGIC_64
            b"\xcf\xfa\xed\xfe",  # MH_CIGAM_64
            b"\xca\xfe\xba\xbe",  # FAT_MAGIC
        ],
    )
    def test_truncated_macho_headers_fail_closed(self, adapter: ReaMcpAdapter, tmp_path: Path, magic: bytes):
        """Mach-O with truncated headers (< 28/32 bytes) fails closed with status=ERROR."""
        f = tmp_path / f"macho_{magic.hex()}.dylib"
        f.write_bytes(magic + b"\x01\x02\x03")

        res = adapter.inspect_binary_layout(str(f), format="Mach-O")
        assert res["status"] == "ERROR"
        assert res["is_simulated"] is False

    def test_macho_adversarial_load_command_overflow(self, adapter: ReaMcpAdapter, tmp_path: Path):
        """Mach-O with corrupted load command count and sizeofcmds logs warning without crashing."""
        magic = b"\xcf\xfa\xed\xfe"
        header = magic + struct.pack("<IIIIIII", 0x01000007, 3, 2, 0xFFFFFFFF, 0xFFFFFFFF, 0x00200085, 0)

        f = tmp_path / "macho_overflow.dylib"
        f.write_bytes(header)

        res = adapter.inspect_binary_layout(str(f), format="Mach-O")
        assert res["status"] == "SUCCESS"
        assert res["details"]["commands_count"] == 0xFFFFFFFF
        assert res["details"]["sizeof_commands"] == 0xFFFFFFFF
        assert any("sizeofcmds" in w for w in res["warnings"])

    @pytest.mark.parametrize(
        "payload,desc",
        [
            (b"", "0-byte DEX"),
            (b"dex\n", "4-byte DEX magic"),
            (b"dex\n035\x00", "8-byte DEX magic + version"),
            (b"dex\n035\x00" + b"\x00" * 20, "28-byte truncated DEX header (below 44 bytes)"),
        ],
    )
    def test_truncated_dex_headers_fail_closed(self, adapter: ReaMcpAdapter, tmp_path: Path, payload: bytes, desc: str):
        """DEX files with truncated headers fail closed with ERROR."""
        f = tmp_path / "corrupt.dex"
        f.write_bytes(payload)

        res = adapter.inspect_binary_layout(str(f), format="DEX")
        assert res["status"] == "ERROR"
        assert res["is_simulated"] is False

    def test_dex_negative_offsets_and_file_size_smaller_than_header(self, adapter: ReaMcpAdapter, tmp_path: Path):
        """DEX file where file_size is smaller than hdr_size fails closed per SPEC-0012."""
        magic = b"dex\n035\x00"
        checksum = 0x12345678
        signature = b"\xaa" * 20
        file_size = 10  # Corrupt: smaller than header size!
        hdr_size = 112
        endian_tag = 0x12345678
        tail = b"\x00" * 40
        data = struct.pack("<8sI20sIII", magic, checksum, signature, file_size, hdr_size, endian_tag) + tail

        f = tmp_path / "dex_negative_size.dex"
        f.write_bytes(data)

        res = adapter.inspect_binary_layout(str(f), format="DEX")
        assert res["status"] == "ERROR"
        assert res["is_simulated"] is False
        assert res["sections"] == []
        assert "Corrupt DEX header" in res["warnings"][0]


# ==============================================================================
# Category 2: JavaScript & Electron Static Analysis Stress
# ==============================================================================


class TestAdversarialJavaScriptAnalysis:
    """Stress tests static JavaScript/Electron scanning with adversarial ASTs and configurations."""

    @pytest.fixture
    def adapter(self) -> ReaMcpAdapter:
        return ReaMcpAdapter()

    def test_malformed_package_json_structures(self, adapter: ReaMcpAdapter, tmp_path: Path):
        """Package directory with corrupt, null, or array package.json records warnings without crashing."""
        # 1. Invalid JSON syntax
        pkg_dir1 = tmp_path / "bad_json"
        pkg_dir1.mkdir()
        (pkg_dir1 / "package.json").write_text("{ unquoted_key: invalid JSON }}}", encoding="utf-8")
        res1 = adapter.analyze_javascript_application(str(pkg_dir1), include_ast=True)
        assert res1["status"] == "SUCCESS"
        assert any("Failed to parse package.json" in w for w in res1["warnings"])

        # 2. package.json with null dependencies
        pkg_dir2 = tmp_path / "null_deps"
        pkg_dir2.mkdir()
        (pkg_dir2 / "package.json").write_text('{"name": "null-app", "dependencies": null}', encoding="utf-8")
        res2 = adapter.analyze_javascript_application(str(pkg_dir2), include_ast=False)
        assert res2["status"] == "SUCCESS"
        assert res2["dependencies_count"] == 0

        # 3. package.json whose root is a JSON array or null
        for label, body in (("list_root", "[1, 2, 3]"), ("null_root", "null")):
            pkg_dir = tmp_path / label
            pkg_dir.mkdir()
            (pkg_dir / "package.json").write_text(body, encoding="utf-8")
            res = adapter.analyze_javascript_application(str(pkg_dir), include_ast=False)
            assert res["status"] == "SUCCESS"
            assert any("must be a JSON object" in w for w in res["warnings"])

    def test_deeply_nested_javascript_ast_and_syntax_errors(self, adapter: ReaMcpAdapter, tmp_path: Path):
        """JavaScript source with extreme nesting, unclosed blocks, and binary corruption."""
        pkg_dir = tmp_path / "nested_js"
        pkg_dir.mkdir()

        deeply_nested_js = "let x = " + ("f(" * 1000) + "1" + (")" * 1000) + ";"
        (pkg_dir / "nested.js").write_text(deeply_nested_js, encoding="utf-8")

        broken_js = "function broken() { const s = 'unclosed string;\n\nwhile(true) { let a = ;"
        (pkg_dir / "syntax_error.js").write_text(broken_js, encoding="utf-8")

        (pkg_dir / "binary.js").write_bytes(b"\x00\xFF\xFE\xFD\x80\x81\x82" * 500)

        res = adapter.analyze_javascript_application(str(pkg_dir), include_ast=True)
        assert res["status"] == "SUCCESS"
        assert res["ast_summary"] is not None
        assert res["ast_summary"]["modules_analyzed"] >= 3

    def test_skips_node_modules_and_ignored_directories(self, adapter: ReaMcpAdapter, tmp_path: Path):
        """Directory traversal ignores node_modules/.git/.venv to avoid dependency noise."""
        pkg_dir = tmp_path / "app_with_deps"
        (pkg_dir / "node_modules" / "evil-pkg").mkdir(parents=True)
        (pkg_dir / "node_modules" / "evil-pkg" / "index.js").write_text(
            "ipcRenderer.send('should:ignore', 1);", encoding="utf-8"
        )
        (pkg_dir / "main.js").write_text("ipcMain.handle('should:keep', () => 1);", encoding="utf-8")

        res = adapter.analyze_javascript_application(str(pkg_dir), include_ast=True)
        channels = [c["channel"] for c in res["ipc_channels"]]
        assert "should:keep" in channels
        assert "should:ignore" not in channels

    def test_large_simulated_javascript_bundle(self, adapter: ReaMcpAdapter, tmp_path: Path):
        """Processes a large JS bundle without memory exhaustion or timeouts."""
        pkg_dir = tmp_path / "large_bundle"
        pkg_dir.mkdir()

        bundle_lines = ["// Synthetic large production bundle"]
        for i in range(10000):
            bundle_lines.append(f"function helper_{i}(a, b) {{ return a + b * {i}; }}")
            if i % 100 == 0:
                bundle_lines.append(f"ipcRenderer.send('channel:{i}', {{ data: {i} }});")
        (pkg_dir / "bundle.min.js").write_text("\n".join(bundle_lines), encoding="utf-8")

        res = adapter.analyze_javascript_application(str(pkg_dir), include_ast=True)
        assert res["status"] == "SUCCESS"
        assert len(res["ipc_channels"]) == 100

    def test_adversarial_ipc_channel_payloads(self, adapter: ReaMcpAdapter, tmp_path: Path):
        """IPC channel strings containing SQLi, XSS, Unicode, spaces, and special symbols."""
        pkg_dir = tmp_path / "ipc_adversarial"
        pkg_dir.mkdir()

        adversarial_js = """
        ipcRenderer.send('admin:drop_tables; DROP TABLE users;--', { id: 1 });
        ipcMain.handle('<script>alert("XSS")</script>', () => true);
        ipcRenderer.send('channel::with::colons::and--dashes', 'msg');
        contextBridge.exposeInMainWorld('bridge<Injection>', { ping: () => 1 });
        ipcRenderer.send('unicode_channel_test', 'hello');
        ipcMain.on('long_payload_' + 'a', () => {});
        """
        (pkg_dir / "ipc.js").write_text(adversarial_js, encoding="utf-8")

        res = adapter.analyze_javascript_application(str(pkg_dir), include_ast=True)
        assert res["status"] == "SUCCESS"
        channels = [c["channel"] for c in res["ipc_channels"]]
        assert "admin:drop_tables; DROP TABLE users;--" in channels
        assert '<script>alert("XSS")</script>' in channels
        assert "channel::with::colons::and--dashes" in channels
        assert "bridge:bridge<Injection>" in channels
        assert "unicode_channel_test" in channels


# ==============================================================================
# Category 3: Managed Members Extraction Stress & ReDoS Guard
# ==============================================================================


class TestAdversarialManagedMembers:
    """Stress tests managed member extraction against Python AST attacks and invalid/unsafe regex filters."""

    @pytest.fixture
    def adapter(self) -> ReaMcpAdapter:
        return ReaMcpAdapter()

    def test_deeply_nested_python_ast(self, adapter: ReaMcpAdapter, tmp_path: Path):
        """Python source file with 50 nested class definitions."""
        py_file = tmp_path / "nested_classes.py"
        code_lines = []
        for i in range(50):
            indent = "    " * i
            code_lines.append(f"{indent}class Level{i}:")
            code_lines.append(f"{indent}    def method_{i}(self): pass")
        py_file.write_text("\n".join(code_lines), encoding="utf-8")

        res = adapter.inspect_managed_members(str(py_file))
        assert res["status"] == "SUCCESS"
        assert res["total_members"] >= 1
        assert res["members"][0]["name"] == "Level0"

    def test_python_syntax_error_fails_closed(self, adapter: ReaMcpAdapter, tmp_path: Path):
        """Python file with unparseable syntax fails closed with ERROR instead of fake symbols."""
        py_file = tmp_path / "syntax_error.py"
        py_file.write_text("def broken_syntax( : : ::: def def class", encoding="utf-8")

        res = adapter.inspect_managed_members(str(py_file))
        assert res["status"] == "ERROR"
        assert res["is_simulated"] is False
        assert res["total_members"] == 0
        assert "SyntaxError" in res["warnings"][0]

    def test_adversarial_regex_filters_and_redos_guard(self, adapter: ReaMcpAdapter, tmp_path: Path):
        """Malformed and ReDoS-prone regex filters return status=ERROR quickly without crashing."""
        py_file = tmp_path / "service.py"
        py_file.write_text("class MyService:\n    def run(self): pass\n", encoding="utf-8")

        malformed_and_redos_filters = [
            "[unclosed_bracket",
            "(?P<broken",
            "*invalid_quantifier",
            "+bad_plus",
            "(?<=lookbehind_error",
            "(a+)+$",
            "a" * 200,
        ]

        for bad_filter in malformed_and_redos_filters:
            t0 = time.monotonic()
            res = adapter.inspect_managed_members(str(py_file), filter=bad_filter)
            elapsed = time.monotonic() - t0
            assert elapsed < 0.1
            assert res["status"] == "ERROR"
            assert res["is_simulated"] is False
            assert res["total_members"] == 0
            assert res["warnings"]

    def test_binary_file_passed_to_inspect_managed_members(self, adapter: ReaMcpAdapter, tmp_path: Path):
        """High-entropy 500KB binary file passed to managed member symbol scanner."""
        bin_file = tmp_path / "high_entropy.dat"
        data = bytearray(os.urandom(500 * 1024))
        data[1000:1016] = b"EmbeddedSymbol01"
        data[5000:5016] = b"ExportedSymbol02"
        bin_file.write_bytes(bytes(data))

        res = adapter.inspect_managed_members(str(bin_file))
        assert res["status"] == "SUCCESS"
        assert res["total_members"] > 0
        names = [m["name"] for m in res["members"]]
        assert "EmbeddedSymbol01" in names or "ExportedSymbol02" in names


# ==============================================================================
# Category 4: Path Containment, Secret Blocklist & Zero-Execution Invariants
# ==============================================================================


class TestFailClosedAndZeroExecutionInvariants:
    """Verifies path containment, sensitive-file blocking, zero-execution, and fail-closed dispatch."""

    @pytest.fixture
    def adapter(self) -> ReaMcpAdapter:
        return ReaMcpAdapter()

    def test_path_containment_blocks_escape(self, tmp_path: Path):
        """Adapter configured with allowed_root blocks traversal paths escaping the root."""
        sandbox = tmp_path / "sandbox"
        sandbox.mkdir()
        outside = tmp_path / "outside_file.bin"
        outside.write_bytes(b"\x00" * 16)

        scoped = ReaMcpAdapter(allowed_root=sandbox)
        with pytest.raises(ReaAdapterError, match="Path containment violation"):
            scoped.inspect_binary_layout(str(sandbox / ".." / "outside_file.bin"))

        with pytest.raises(ReaAdapterError, match="Path containment violation"):
            scoped.inspect_managed_members(str(outside))

    @pytest.mark.parametrize(
        "secret_name",
        [".env", ".env.production", "server.key", "cert.pem", ".session_secret", "id_rsa"],
    )
    def test_sensitive_credential_files_blocked(self, adapter: ReaMcpAdapter, tmp_path: Path, secret_name: str):
        """Credential and key files are unconditionally rejected even in simulation mode."""
        secret_file = tmp_path / secret_name
        secret_file.write_text("SECRET=TOP_SECRET_VALUE", encoding="utf-8")

        with pytest.raises(ReaAdapterError, match="Access denied"):
            adapter.inspect_managed_members(str(secret_file))

        sim_adapter = ReaMcpAdapter(allow_simulation_fallback=True)
        with pytest.raises(ReaAdapterError, match="Access denied"):
            sim_adapter.inspect_binary_layout(str(secret_file))

    def test_zero_binary_execution_guarantee(
        self, adapter: ReaMcpAdapter, tmp_path: Path, monkeypatch: pytest.MonkeyPatch
    ):
        """Ensures neither subprocess.Popen, os.system, nor exec is ever invoked during binary inspection."""
        import subprocess

        def forbid_exec(*args, **kwargs):
            raise RuntimeError("CRITICAL VIOLATION: Subprocess execution attempted during inspection!")

        monkeypatch.setattr(subprocess, "Popen", forbid_exec)
        monkeypatch.setattr(subprocess, "call", forbid_exec)
        monkeypatch.setattr(subprocess, "run", forbid_exec)
        monkeypatch.setattr(os, "system", forbid_exec)

        script_file = tmp_path / "malicious_runner.bat"
        script_file.write_text("@echo off\nexit /b 1\n", encoding="utf-8")

        res_bin = adapter.inspect_binary_layout(str(script_file), format="auto")
        assert res_bin["status"] == "ERROR"
        assert res_bin["is_simulated"] is False

        res_mem = adapter.inspect_managed_members(str(script_file))
        assert res_mem["status"] in ("SUCCESS", "ERROR")

    def test_execute_tool_schema_validation_and_fail_closed(self, adapter: ReaMcpAdapter):
        """Dispatcher strictly rejects non-string or missing arguments with structured ValueError."""
        with pytest.raises(ValueError, match="Missing required string parameter: file_path"):
            adapter.execute_tool("inspect_binary_layout", {"file_path": 123})

        with pytest.raises(ValueError, match="Missing required string parameter: file_path"):
            adapter.execute_tool("inspect_binary_layout", {})

        with pytest.raises(ValueError, match="Missing required string parameter: package_path"):
            adapter.execute_tool("analyze_javascript_application", {"package_path": None})

        with pytest.raises(ValueError, match="Missing required string parameter: target_path"):
            adapter.execute_tool("inspect_managed_members", {"target_path": []})

        with pytest.raises(ValueError, match="Unknown REA tool"):
            adapter.execute_tool("malicious_privilege_escalation")

    def test_null_format_argument_handling(self, adapter: ReaMcpAdapter, tmp_path: Path):
        """format=None is gracefully handled without AttributeError and fails closed on unknown bytes."""
        dummy = tmp_path / "dummy.bin"
        dummy.write_bytes(b"\x00" * 32)
        res = adapter.inspect_binary_layout(str(dummy), format=None)  # type: ignore
        assert res["status"] == "ERROR"
        assert res["is_simulated"] is False
