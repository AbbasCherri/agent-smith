from os import environ, getenv
from pathlib import Path

def load_env(path=".env"):
    env_path = Path(path)

    if not env_path.exists():
        return

    with open(env_path, "r") as f:
        for line in f:
            line = line.strip()

            if not line or line.startswith("#") or "=" not in line:
                continue

            key, value = line.split("=", 1)

            environ.setdefault(key, value)

if __name__ == "__main__":
    load_env()

    print(getenv("TEST"))