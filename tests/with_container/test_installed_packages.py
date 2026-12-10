import pytest

from devtool.software_list import Package, list_packages
from tests.constants import REPO_ROOT
from tests.with_container.utils.container import Container

package_name_to_executable_name = {
    "coreutils-single": "coreutils",
    "git-core": "git",
    "findutils": "find",
    "gawk": "awk",
    "gettext-envsubst": "envsubst",
    "awscli": "aws",
    "huggingface-hub": "hf",
    "openssh-clients": "ssh",
}

# overrides for tools that don't support a simple --version flag
version_arg_overrides = {
    "tkn": ["version", "--component", "client"],
    "cosign": ["version"],
    "opm": ["version"],
    "oras": ["version"],
    "kubectl": ["version", "--client"],
    "oc": ["version", "--client"],
    "hf": ["version"],
    "ssh": ["-V"],
}

# these don't ship executables but only configuration files or other dependencies of other tools
meta_packages = {"containers-common", "containers-common-extra"}

expected_packages = [p for p in list_packages(REPO_ROOT) if p.name not in meta_packages]
packages_param = [pytest.param(package, id=package.name) for package in expected_packages]


@pytest.mark.parametrize("package", packages_param)
def test_package_is_installed(package: Package, task_runner_container: Container) -> None:
    executable_name = package_name_to_executable_name.get(package.name, package.name)
    task_runner_container.run_cmd(["command", "-v", executable_name])


@pytest.mark.parametrize("package", packages_param)
def test_package_returns_correct_version(
    package: Package, task_runner_container: Container
) -> None:
    executable_name = package_name_to_executable_name.get(package.name, package.name)

    if executable_name in ("microdnf", "olot"):
        pytest.skip(f"{executable_name} doesn't have a version flag")
    if executable_name == "subscription-manager":
        pytest.skip("'subscription-manager version' requires root and makes network calls")

    version_args = version_arg_overrides.get(executable_name, ["--version"])
    proc = task_runner_container.run_cmd([executable_name, *version_args])

    if executable_name == "jq":
        pytest.xfail("jq from the RPM doesn't currently return a correct version string")

    # drop the release part from RPM versions
    expect_version, _, _ = package.version.partition("-")

    if proc.stdout:
        assert expect_version in proc.stdout
    else:
        assert expect_version in proc.stderr
