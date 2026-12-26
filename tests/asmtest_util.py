"""Helpers shared by the assembler tests (not a test module itself)."""

from __future__ import annotations

import contextlib
import io
import sys
import tempfile
import unittest
from pathlib import Path
from typing import Optional

ROOT = Path(__file__).resolve().parents[1]
TOOLS = ROOT / "tools"
if str(TOOLS) not in sys.path:
    sys.path.insert(0, str(TOOLS))

from asmcore import Assembler, AssemblyFailed  # noqa: E402


def assemble(cls: type[Assembler], source: str, *, base: Optional[int] = None, size: Optional[int] = None,
             fill: int = 0, defines: Optional[dict[str, str]] = None, include_dirs: Optional[list[str]] = None,
             name: str = "<test>") -> bytes:
    """Assemble `source` and return the flat image (raises AssemblyFailed on errors)."""
    asm = cls(include_dirs=include_dirs, defines=defines)
    asm.assemble_source(source, name)
    return asm.build_image(base, size, fill)


def diagnostics(cls: type[Assembler], source: str, **kwargs) -> list[str]:  # type: ignore[no-untyped-def]
    """The error messages of a source that must fail."""
    try:
        assemble(cls, source, **kwargs)
    except AssemblyFailed as failure:
        return failure.diagnostics
    raise AssertionError("assembly succeeded but was expected to fail:\n" + source)


def run_cli(main, argv: list[str]) -> tuple[int, str]:  # type: ignore[no-untyped-def]
    """Run a tool's main(argv); return (exit code, stderr text)."""
    err = io.StringIO()
    with contextlib.redirect_stderr(err):
        try:
            code = main(argv)
        except SystemExit as exit_:  # argparse errors
            code = int(exit_.code or 0)
    return code, err.getvalue()


class AsmTestCase(unittest.TestCase):
    """Base class: a CPU class, a prologue, and table-driven checks."""

    CPU: type[Assembler]
    PROLOGUE = "        org 0\n"

    def build(self, source: str, **kwargs) -> bytes:  # type: ignore[no-untyped-def]
        return assemble(self.CPU, source, **kwargs)

    def hex(self, source: str, **kwargs) -> str:  # type: ignore[no-untyped-def]
        return self.build(self.PROLOGUE + source, **kwargs).hex().upper()

    def check_table(self, table: list[tuple[str, str]]) -> None:
        """Each row is (source line(s), expected hex of the assembled bytes)."""
        for source, expected in table:
            with self.subTest(source=source):
                self.assertEqual(self.hex("        " + source), expected.replace(" ", ""))

    def check_errors(self, table: list[tuple[str, str]]) -> None:
        """Each row is (source, text that must appear in the diagnostics)."""
        for source, needle in table:
            with self.subTest(source=source):
                text = "\n".join(diagnostics(self.CPU, self.PROLOGUE + source))
                self.assertIn(needle, text)

    def tmpdir(self) -> Path:
        tmp = tempfile.TemporaryDirectory()
        self.addCleanup(tmp.cleanup)
        return Path(tmp.name)
