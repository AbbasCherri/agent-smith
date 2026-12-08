import subprocess
from subprocess import CompletedProcess
from sandbox_config import SandboxConfig
import argparse
from typing import List
import ast
from ast import AST

class UnAuthorizedImportException(Exception):
    """
    Thrown when there is an unauthorized import within the script
    """
    pass


def sandbox(script_path: str) -> str:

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
    Validates and Cleans the script to be run within the sandbox.

    Args: 
    script_path (str): The absolute path to the script. 
    """
    config: SandboxConfig = SandboxConfig()

    dirty_import, line = _validate_imports(script_path, config.authorized_imports)
    if dirty_import:
        raise UnAuthorizedImportException(f"Unauthorized import in {line}")


def _validate_imports(script_path: str, auth_imports: List[str]) -> tuple[bool, str]:
    """
    Validates that there are no unauthorized imports in the script.

    This is done through an Abstract Syntax Tree (AST) for effciency
 
    Args:
    script_path (str): The path of the script.
    authorized_imports (List[str]): The allow list of the imports 

    Returns dirty_import, line (tuple[bool, str]): A tuple representing whether there is unauthroized import and where. 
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