"""一键验收：启动内置 Mock → schema 校验 → 执行 YAML 用例 → 生成 HTML 报告。

用法：python3.11 examples/smoke/run_smoke.py
"""
from __future__ import annotations

import os
import subprocess
import sys
from pathlib import Path

ROOT = Path(__file__).resolve().parents[2]
SMOKE = ROOT / "examples" / "smoke"
CASES = SMOKE / "cases"
CONFIG = SMOKE / "config.yml"
PYTHON_DIR = ROOT / "python"
FF_TOOL = ROOT / "flowforge-testing" / "scripts" / "ff_tool.py"

sys.path.insert(0, str(SMOKE))
from mock_server import start  # noqa: E402


def run(cmd: list[str], cwd: Path) -> int:
    env = os.environ.copy()
    env["PYTHONIOENCODING"] = "utf-8"
    env["PYTHONPATH"] = os.pathsep.join(
        [str(ROOT / "shared" / "py"), str(PYTHON_DIR), env.get("PYTHONPATH", "")]
    )
    print(f"\n$ {' '.join(cmd)}", flush=True)
    res = subprocess.run(cmd, cwd=str(cwd), env=env, check=False)
    return res.returncode


def main() -> int:
    server = start()
    print(f"Mock 服务已启动：http://127.0.0.1:{server.server_port}")
    try:
        rc1 = run(
            [sys.executable, str(FF_TOOL), "validate", "--yamlDir", str(CASES),
             "--config-dir", str(SMOKE)],
            ROOT,
        )
        if rc1 != 0:
            print("schema 校验失败", file=sys.stderr)
            return rc1
        rc2 = run(
            [sys.executable, str(PYTHON_DIR / "main.py"), "--config", str(CONFIG),
             "--yamlDir", str(CASES), "--envName", "smoke", "--apiMode", "single"],
            PYTHON_DIR,
        )
        reports = sorted((PYTHON_DIR / "report").glob("*.html"), key=lambda p: p.stat().st_mtime)
        if reports:
            print(f"\nHTML 报告：{reports[-1]}")
        return rc2
    finally:
        server.shutdown()


if __name__ == "__main__":
    raise SystemExit(main())
