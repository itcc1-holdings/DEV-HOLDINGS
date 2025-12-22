import sys
import subprocess
import os

# List of your required packages
required_packages = ["fs==2.4.16", "vuefinder-wsgi==1.3.3", "munch==4.0.0"]


def _install_one(package: str, args: list[str] = []):
    cmd = [sys.executable, "-m", "pip", "install", package] + args
    print(" ".join(cmd))
    subprocess.check_call(cmd)


def _pip_args() -> list[str]:
    args = os.environ.get("CLOUDLINK_PIP_ARGS", "")
    if len(args) > 0:
        return args.split(" ")
    return []


def install(required_packages: list[str]):
    get_pckg = subprocess.check_output(["python3", "-m", "pip", "freeze"])
    installed_packages = [r.decode() for r in get_pckg.split()]

    for packg in required_packages:
        if packg in installed_packages:
            continue

        print("installing package %s" % packg)
        _install_one(packg, _pip_args())

    # reload sys.path CREDIT: https://stackoverflow.com/a/69542364/3140799
    import site
    from importlib import reload

    reload(site)


install(required_packages)
