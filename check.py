from pathlib import Path
import json
import os
import shutil
import subprocess
import sys
from tempfile import TemporaryDirectory

root = Path(__file__).resolve().parent
schema = json.loads((root / "check.json").read_text(encoding="utf-8"))

def java(binary):
    home = os.environ.get("SURFINGCODER_JAVA_HOME") or os.environ.get("JAVA_HOME")
    if not home:
        return binary
    name = binary + (".exe" if os.name == "nt" else "")
    return str(Path(home) / "bin" / name)

def prepare():
    if "{java}" in schema["command"]:
        (root / "bin").mkdir(exist_ok=True)
        subprocess.run([java("javac"), "-Xlint:all", "-Werror", "-d", "bin", "Main.java"],
                       cwd=root, check=True, timeout=60)
    if "{native}" in schema["command"]:
        (root / "bin").mkdir(exist_ok=True)
        if os.name == "nt":
            command_line = ["cl", "/nologo", "/std:c++20", "/EHsc", "/W4", "/WX",
                            r"/Fe:bin\cache-trace.exe", r"/Fo:bin\main.obj", "main.cpp"]
            environment = os.environ.get("SURFINGCODER_VCVARS64")
            if environment:
                if not Path(environment).is_file() or any(char in environment for char in '"%!\r\n'):
                    raise RuntimeError("Set SURFINGCODER_VCVARS64 to a valid Visual Studio environment script.")
                comspec = os.environ.get("ComSpec", "cmd.exe")
                command_line = f'"{comspec}" /d /c call "{environment}" >nul && ' + subprocess.list2cmdline(command_line)
        else:
            command_line = [os.environ.get("CXX", "c++"), "-std=c++20", "-Wall", "-Wextra", "-Werror",
                            "-pedantic", "-O2", "-o", "bin/cache-trace", "main.cpp"]
        subprocess.run(command_line, cwd=root, check=True, timeout=60)

def command():
    tools = {"{python}": sys.executable, "{bash}": "bash", "{java}": java("java")}
    native = "cache-trace.exe" if os.name == "nt" else "cache-trace"
    tools["{native}"] = str(root / "bin" / native)
    if os.name == "nt" and "{bash}" in schema["command"]:
        git = shutil.which("git")
        if not git:
            raise RuntimeError("Git Bash is required on Windows.")
        tools["{bash}"] = str(Path(git).resolve().parents[1] / "bin/bash.exe")
    return [tools.get(element, element) for element in schema["command"]]

def run(fixture, *flags):
    return subprocess.run([*command(), fixture, *schema["arguments"], *flags], cwd=root, capture_output=True,
                          text=True, encoding="utf-8", timeout=45)

if __name__ == "__main__":
    prepare()
    sample = run(schema["sample"])
    assert sample.returncode == 0, sample.stderr
    assert sample.stdout == schema['expected'], sample.stdout
    invalid = run(schema["invalid"])
    assert invalid.returncode == 2 and invalid.stderr, invalid.stdout
    with TemporaryDirectory() as folder:
        trace = Path(folder) / "Windows trace.txt"
        trace.write_bytes(b"\xef\xbb\xbf " + (root / schema["sample"]).read_bytes())
        summary = run(trace, "--summary")
    assert summary.returncode == 0, summary.stderr
    assert summary.stdout.splitlines() == [
        "Frames: 3 | References: 9",
        "FIFO: 3 hits, 6 misses, 3 evictions, 33.33% hit rate",
        "LRU: 1 hits, 8 misses, 5 evictions, 11.11% hit rate",
    ], summary.stdout
    print("Sample, UTF-8 BOM, summary and invalid input checks passed.")
