"""Package only the standalone runtime, never the operator's working directory."""
from pathlib import Path
import hashlib
import re
import shutil
import subprocess
import sys

root = Path(__file__).resolve().parent


def package(out, revision):
    if not re.fullmatch("[0-9a-f]{40}", revision):
        raise ValueError("Expected source commit")
    out.mkdir()
    (out/"pilot").mkdir()
    for filename in ["ds918.sh", "pilot/standalone.liq", "LICENSE", "VERSION", "DS918.md"]:
        shutil.copyfile(root/filename, out/filename)
    compose = (root/"compose.standalone.yaml").read_text(encoding="utf8")
    names = []
    for role, build in [
        ("app", "  build:\n    context: .\n    dockerfile: Dockerfile.standalone"),
        ("icecast", "    build: {context: ./pilot, target: server}"),
        ("reserve", "    build: {context: ./pilot, target: source}"),
    ]:
        if compose.count(build) != 1:
            raise ValueError("Unexpected Compose build definition")
        image = f"musicx918-{role}:{revision[:12]}"
        names.append(image)
        indent = "  " if role == "app" else "    "
        compose = compose.replace(build, f"{indent}image: {image}\n{indent}pull_policy: never")
        command = ["docker", "build", "--platform", "linux/amd64", "-t", image,
                   "--label", "org.opencontainers.image.revision="+revision]
        if role == "app":
            command += ["-f", "Dockerfile.standalone", "."]
        else:
            command += ["--target", "server" if role == "icecast" else "source", "./pilot"]
        subprocess.run(command, cwd=root, check=True)
    if "build:" in compose:
        raise ValueError("Build in offline compose")
    (out/"compose.standalone.yaml").write_text(compose, encoding="utf8")
    (out/"SOURCE.txt").write_text("https://github.com/MarkusKeller8200/markussxch-musicx-streaming/tree/"+revision+"\n")
    subprocess.run(["docker", "image", "save", "-o", str(out/"images.tar"), *names], check=True)
    shutil.copyfile(root/"install-ds918.sh", out/"install-ds918.sh")
    with (out/"SHA256SUMS").open("w") as manifest:
        for path in sorted(out.rglob("*")):
            if path.is_file() and path.name != "SHA256SUMS":
                with path.open("rb") as stream:
                    digest = hashlib.file_digest(stream, "sha256").hexdigest()
                print(digest, " "+path.relative_to(out).as_posix(), file=manifest)


if __name__ == "__main__":
    package(Path(sys.argv[1]).resolve(), sys.argv[2])
