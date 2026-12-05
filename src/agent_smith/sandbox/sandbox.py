import subprocess
from sandbox_config import SandboxConfig

cpu_count: int = 1
script: str = "src/agent_smith/sandbox/untrusted_script.py"
sandbox_config: SandboxConfig = SandboxConfig()

response: subprocess.CompletedProcess = subprocess.run(
    ["podman", "run", "--rm", 
    "--network", "none", 
    "--read-only", 
    "--read-only-tmpfs=false",
    "--memory", f"{sandbox_config.max_memory_mb}m",
    "--timeout", f"{sandbox_config.max_execution_time_seconds}",
    "--cpus", f"{cpu_count}",
    "--pids-limit", "50",
    "--security-opt", "no-new-privileges",
    "--cap-drop", "ALL",
    "--user", "sandbox",
    "-v", f"./{script}:/home/sandbox/script.py:ro,Z",
    "sandbox:python",
    "python3", "/home/sandbox/script.py"
    ],
    capture_output=True,
    text=True,
)


if __name__ == "__main__":
    print(response.stdout)
    print(response.stderr)