import pytest
from pydantic import ValidationError

from sandbox_config import SandboxConfig


def test_default_limits():
    config = SandboxConfig()
    assert config.max_execution_time_seconds == 30
    assert config.max_memory_mb == 512


def test_default_allowed_directories():
    assert SandboxConfig().allowed_directories == ["/testbed", "/tmp/agent"]


def test_authorized_imports_allow_safe_modules():
    imports = SandboxConfig().authorized_imports
    for module in ("math", "json", "collections", "itertools", "re"):
        assert module in imports


def test_authorized_imports_block_dangerous_modules():
    imports = SandboxConfig().authorized_imports
    for module in ("os", "sys", "subprocess", "socket"):
        assert module not in imports


def test_default_lists_are_independent_per_instance():
    a, b = SandboxConfig(), SandboxConfig()
    a.authorized_imports.append("os")
    a.allowed_directories.append("/etc")
    assert "os" not in b.authorized_imports
    assert "/etc" not in b.allowed_directories


def test_constructor_overrides():
    config = SandboxConfig(
        authorized_imports=["math"],
        allowed_directories=["/x"],
        max_execution_time_seconds=5,
        max_memory_mb=64,
    )
    assert config.authorized_imports == ["math"]
    assert config.allowed_directories == ["/x"]
    assert config.max_execution_time_seconds == 5
    assert config.max_memory_mb == 64


@pytest.mark.parametrize("field", ["max_memory_mb", "max_execution_time_seconds"])
def test_rejects_non_numeric_limits(field):
    with pytest.raises(ValidationError):
        SandboxConfig.model_validate({field: "abc"})
