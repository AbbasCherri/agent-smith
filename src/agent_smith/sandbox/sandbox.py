import subprocess
from subprocess import CompletedProcess
from sandbox_config import SandboxConfig
import argparse
from typing import List
import ast
from ast import AST

class UnAuthorizedImportException(Exception):
    """
    Raised when there is an unauthorized import within the script.
    """
    pass


def sandbox(script_path: str) -> str:
    """
    Run a Python script inside the sandbox and return its stdout.

    The sandbox is a rootless-style podman container on Alpine Linux 3.23 with
    no network access, a read-only filesystem, and CPU, memory, PID and time
    limits. CPU count and PID limit are read from the command line
    (--cpu-count, --pid-limit).

    Args:
        script_path (str): Path to the Python script to run.

    Returns:
        str: The script's standard output.

    Raises:
        UnAuthorizedImportException: If the script imports a module that is
            not on the allow list.
    """

    parser = argparse.ArgumentParser(description="Sandbox Options")

    parser.add_argument("-c", "--cpu-count", type=float, default=1, help="Number of CPU cores the sandbox may use")
    parser.add_argument("-pl", "--pid-limit", type=int, default=50, help="Number of PIDs allowed within the sandbox")

    args = parser.parse_args()

    cpu_count: float = args.cpu_count
    pid_count: int = args.pid_limit

    try:
        _sanatize_script(script_path)
    except FileNotFoundError as e:
        print(e)

    sandbox_config: SandboxConfig = SandboxConfig()

    response: CompletedProcess = subprocess.run(
        ["podman", "run", "--rm", 
        "--network", "none", 
        "--read-only", 
        "--read-only-tmpfs=false",
        "--memory", f"{sandbox_config.max_memory_mb}m",
        "--timeout", f"{sandbox_config.max_execution_time_seconds}",
        "--cpus", f"{cpu_count}",
        "--pids-limit", f"{pid_count}",
        "--security-opt", "no-new-privileges",
        "--cap-drop", "ALL",
        "--user", "sandbox",
        "-v", f"./{script_path}:/home/sandbox/script.py:ro,Z",
        "sandbox:python",
        "python3", "/home/sandbox/script.py"
        ],
        capture_output=True,
        text=True,
    )


    return response.stdout

def _sanatize_script(script_path: str) -> None:
    """
    Check that the script is safe to run in the sandbox.

    Currently this only verifies that every import is on the allow list in
    SandboxConfig.authorized_imports. The script is not modified.

    Args:
        script_path (str): Path to the Python script to check.

    Raises:
        UnAuthorizedImportException: If the script imports a module that is
            not authorized.
        FileNotFoundError: If script_path does not exist.
        SyntaxError: If the script cannot be parsed.
    """
    config: SandboxConfig = SandboxConfig()

    dirty_import, line = _validate_imports(script_path, config.authorized_imports)
    if dirty_import:
        raise UnAuthorizedImportException(f"Unauthorized import in {line}")


def _validate_imports(script_path: str, auth_imports: List[str]) -> tuple[bool, str]:
    """
    Check that the script imports only authorized modules.

    The script is parsed into an Abstract Syntax Tree (AST) and every
    'import' / 'from ... import' statement is checked. Only the top-level
    package is compared against the allow list, so 'os.path' is allowed
    if 'os' is. Relative imports are rejected.

    Args:
        script_path (str): Path to the Python script to check.
        auth_imports (List[str]): Allow list of top-level module names.

    Returns:
        tuple[bool, str]: '(True, message)' for the first unauthorized import
            found, where message names the import and its line number.
            `(False, "")` if all imports are authorized.

    Raises:
        FileNotFoundError: If script_path does not exist.
        SyntaxError: If the script cannot be parsed.
    """

    with open(script_path, "r") as f:
        tree: AST = ast.parse(f.read(), filename=script_path)

    for node in ast.walk(tree):
        names: list[str] = []

        if isinstance(node, ast.Import):
            [names.append(alias.name) for alias in node.names]
        
        elif isinstance(node, ast.ImportFrom):
            names.append(node.module or "")
        else:
            continue

        for name in names:
            if name.split(".")[0] not in auth_imports:
                name = f"import {name}" if "import" not in name else name
                return True, f"unauthorized import '{name}' at line {node.lineno}"

    return False, ""

if __name__ == "__main__":
    file_path: str = input("Input file path:\n>>")
    sandbox(file_path)