"""Check the workbench development environment on a Windows machine.

Usage:
    .venv/Scripts/python.exe workbench/scripts/check_env.py
    .venv/Scripts/python.exe workbench/scripts/check_env.py --smoke
    .venv/Scripts/python.exe workbench/scripts/check_env.py --qt-root D:/Qt/6.8.3/msvc2022_64 --smoke

Exit code 0 means all required checks passed. The script never deletes files.
"""

from __future__ import annotations

import argparse
import os
import re
import shutil
import subprocess
import sys
from pathlib import Path

REPO_ROOT = Path(__file__).resolve().parents[2]
SMOKE_SOURCE = REPO_ROOT / "workbench" / "qt_smoke"
SMOKE_BUILD = REPO_ROOT / "runtime" / "qt_smoke_build"
CLIENT_SOURCE = REPO_ROOT / "workbench" / "client-qt"
CLIENT_BUILD = REPO_ROOT / "runtime" / "workbench_client_build"


def _tail(text: str, lines: int = 12) -> str:
    return "\n".join(text.strip().splitlines()[-lines:])


def run(
    cmd: list[Path | str],
    *,
    timeout: int = 180,
    env: dict[str, str] | None = None,
) -> subprocess.CompletedProcess[str]:
    return subprocess.run(
        [str(part) for part in cmd],
        cwd=str(REPO_ROOT),
        env=env,
        text=True,
        encoding="utf-8",
        errors="replace",
        capture_output=True,
        timeout=timeout,
    )


def pick_python() -> Path:
    venv_python = REPO_ROOT / ".venv" / "Scripts" / "python.exe"
    if venv_python.exists():
        return venv_python
    return Path(sys.executable)


def find_visual_studio() -> Path | None:
    vswhere = (
        Path(os.environ.get("ProgramFiles(x86)", r"C:\Program Files (x86)"))
        / "Microsoft Visual Studio"
        / "Installer"
        / "vswhere.exe"
    )
    if not vswhere.exists():
        return None
    result = run(
        [
            vswhere,
            "-latest",
            "-products",
            "*",
            "-requires",
            "Microsoft.VisualStudio.Component.VC.Tools.x86.x64",
            "-property",
            "installationPath",
        ],
        timeout=30,
    )
    if result.returncode != 0:
        return None
    for line in result.stdout.splitlines():
        candidate = Path(line.strip())
        if candidate.exists():
            return candidate
    return None


def find_cmake_ninja(vs_root: Path | None) -> tuple[Path | None, Path | None]:
    if vs_root is not None:
        cmake = (
            vs_root
            / "Common7"
            / "IDE"
            / "CommonExtensions"
            / "Microsoft"
            / "CMake"
            / "CMake"
            / "bin"
            / "cmake.exe"
        )
        ninja = (
            vs_root
            / "Common7"
            / "IDE"
            / "CommonExtensions"
            / "Microsoft"
            / "CMake"
            / "Ninja"
            / "ninja.exe"
        )
        if not cmake.exists():
            cmake = Path(shutil.which("cmake") or "")
        if not ninja.exists():
            ninja = Path(shutil.which("ninja") or "")
        return (cmake if cmake.exists() else None), (ninja if ninja.exists() else None)

    cmake_path = shutil.which("cmake")
    ninja_path = shutil.which("ninja")
    return (
        Path(cmake_path) if cmake_path else None,
        Path(ninja_path) if ninja_path else None,
    )


def find_qt(explicit: str | None) -> Path | None:
    candidates: list[Path] = []
    if explicit:
        candidates.append(Path(explicit))
    for env_name in ("QT_ROOT", "QT_DIR"):
        if os.environ.get(env_name):
            candidates.append(Path(os.environ[env_name]))

    for base in (Path("D:/Qt"), Path("C:/Qt"), Path("E:/Qt")):
        if base.is_dir():
            candidates.extend(sorted(base.glob("*/msvc2022_64"), reverse=True))
            candidates.extend(sorted(base.glob("*/msvc2019_64"), reverse=True))

    for candidate in candidates:
        if (candidate / "lib" / "cmake" / "Qt6" / "Qt6Config.cmake").exists() and (
            candidate / "bin" / "windeployqt.exe"
        ).exists():
            return candidate
    return None


def detect_vs_generator(cmake: Path) -> str | None:
    result = run([cmake, "--help"], timeout=30)
    if result.returncode != 0:
        return None
    generators = re.findall(
        r"^\*?\s*(Visual Studio \d+ \d{4})\s+=", result.stdout, flags=re.MULTILINE
    )
    return generators[0] if generators else None


def main() -> int:
    parser = argparse.ArgumentParser(description="Check workbench dev environment.")
    parser.add_argument("--qt-root", default=None, help="Qt MSVC kit directory, e.g. D:/Qt/6.8.3/msvc2022_64")
    parser.add_argument("--smoke", action="store_true", help="also configure, build, and run the Qt smoke app")
    parser.add_argument("--client-build", action="store_true", help="also configure and build workbench/client-qt")
    parser.add_argument("--generator", default=None, help="CMake generator override (e.g. 'Visual Studio 18 2026')")
    args = parser.parse_args()

    failures: list[str] = []

    def report(ok: bool, name: str, detail: str = "") -> None:
        print(f"[{'PASS' if ok else 'FAIL'}] {name}" + (f" — {detail}" if detail else ""))
        if not ok:
            failures.append(name)

    python = pick_python()
    report(
        python.exists() and sys.version_info >= (3, 11),
        "Python >= 3.11",
        f"{python} | {sys.version.split()[0]}",
    )
    report((REPO_ROOT / ".venv" / "Scripts" / "python.exe").exists(), ".venv exists", str(REPO_ROOT / ".venv"))

    deps = run(
        [
            python,
            "-c",
            "import fastapi, uvicorn, pydantic, openai, dotenv, httpx, langgraph, langchain_openai; "
            "from importlib.metadata import version; "
            "print(f'fastapi={fastapi.__version__} uvicorn={uvicorn.__version__} "
            "pydantic={pydantic.__version__} langgraph={version(\"langgraph\")} "
            "langchain-openai={version(\"langchain-openai\")}')",
        ],
        timeout=30,
    )
    report(deps.returncode == 0, "Python dependencies", deps.stdout.strip() or _tail(deps.stderr))

    vs_root = find_visual_studio()
    report(vs_root is not None, "Visual Studio C++ toolchain", str(vs_root) if vs_root else "not found via vswhere")
    if vs_root is not None:
        cl_candidates = sorted((vs_root / "VC" / "Tools" / "MSVC").glob("*/bin/Hostx64/x64/cl.exe"))
        report(bool(cl_candidates), "MSVC cl.exe x64", str(cl_candidates[-1]) if cl_candidates else "not found")

    cmake, ninja = find_cmake_ninja(vs_root)
    report(cmake is not None, "CMake", str(cmake) if cmake else "not found")
    report(ninja is not None, "Ninja", str(ninja) if ninja else "not found")

    qt = find_qt(args.qt_root)
    report(qt is not None, "Qt 6 MSVC kit", str(qt) if qt else "not found (use --qt-root)")

    backend = run(
        [
            python,
            "-m",
            "unittest",
            "workbench.server.test_workbench",
            "workbench.server.test_langgraph_orchestrator",
            "workbench.server.test_project_store",
            "-q",
        ],
        timeout=120,
    )
    report(backend.returncode == 0, "workbench backend tests", _tail(backend.stderr or backend.stdout, 4))

    d3 = run([python, "week1/test_tools.py", "-q"], timeout=60)
    report(d3.returncode == 0, "D3 tool tests", _tail(d3.stderr or d3.stdout, 4))

    if args.smoke:
        if qt is None or cmake is None:
            report(False, "Qt smoke build", "Qt or CMake missing")
        else:
            generator = args.generator or detect_vs_generator(cmake)
            if not generator:
                report(False, "Qt smoke build", "no Visual Studio generator detected")
            else:
                configure = run(
                    [
                        cmake,
                        "-S",
                        SMOKE_SOURCE,
                        "-B",
                        SMOKE_BUILD,
                        "-G",
                        generator,
                        "-A",
                        "x64",
                        f"-DCMAKE_PREFIX_PATH={qt}",
                    ],
                    timeout=180,
                )
                report(
                    configure.returncode == 0,
                    f"Qt smoke configure ({generator})",
                    _tail(configure.stdout + configure.stderr, 5) if configure.returncode else "",
                )
                if configure.returncode == 0:
                    build = run(
                        [cmake, "--build", SMOKE_BUILD, "--config", "Release"],
                        timeout=240,
                    )
                    report(
                        build.returncode == 0,
                        "Qt smoke build",
                        _tail(build.stdout + build.stderr, 5) if build.returncode else "",
                    )
                    exe = SMOKE_BUILD / "Release" / "workbench_qt_smoke.exe"
                    if build.returncode == 0 and exe.exists():
                        env = os.environ.copy()
                        env["PATH"] = str(qt / "bin") + os.pathsep + env.get("PATH", "")
                        env["QT_QPA_PLATFORM"] = "offscreen"
                        try:
                            smoke_run = subprocess.run(
                                [str(exe)], env=env, timeout=30, capture_output=True, text=True
                            )
                            report(
                                smoke_run.returncode == 0,
                                "Qt smoke run (offscreen)",
                                f"exit={smoke_run.returncode}",
                            )
                        except subprocess.TimeoutExpired:
                            report(False, "Qt smoke run (offscreen)", "timed out")
                    else:
                        report(False, "Qt smoke executable", str(exe))

    if args.client_build:
        if qt is None or cmake is None:
            report(False, "Qt client build", "Qt or CMake missing")
        else:
            generator = args.generator or detect_vs_generator(cmake)
            if not generator:
                report(False, "Qt client build", "no Visual Studio generator detected")
            else:
                configure = run(
                    [
                        cmake,
                        "-S",
                        CLIENT_SOURCE,
                        "-B",
                        CLIENT_BUILD,
                        "-G",
                        generator,
                        "-A",
                        "x64",
                        f"-DCMAKE_PREFIX_PATH={qt}",
                    ],
                    timeout=180,
                )
                report(
                    configure.returncode == 0,
                    f"Qt client configure ({generator})",
                    _tail(configure.stdout + configure.stderr, 5) if configure.returncode else "",
                )
                if configure.returncode == 0:
                    build = run(
                        [cmake, "--build", CLIENT_BUILD, "--config", "Release"],
                        timeout=300,
                    )
                    client_exe = CLIENT_BUILD / "Release" / "workbench_client.exe"
                    report(
                        build.returncode == 0 and client_exe.exists(),
                        "Qt client build",
                        str(client_exe) if client_exe.exists() else _tail(build.stdout + build.stderr, 5),
                    )

    print()
    if failures:
        print(f"结果：{len(failures)} 项未通过：{', '.join(failures)}")
        return 1
    print("结果：全部通过，测试环境就绪。")
    return 0


if __name__ == "__main__":
    raise SystemExit(main())
