"""Transfer the local standalone build between trusted Linux/amd64 hosts."""
import argparse
import hashlib
import json
from pathlib import Path
import re
import subprocess
import tempfile

SERVICES = ("core", "sender", "import", "web", "player", "liquidsoap", "icecast")
VERSION = Path(__file__).with_name("VERSION").read_text().strip()


def docker(*args):
    return subprocess.check_output(["docker", *args], text=True, timeout=900).strip()


def digest(path):
    with path.open("rb") as stream:
        return hashlib.file_digest(stream, "sha256").hexdigest()


def inspect(tag):
    info = docker("image", "inspect", "--format", "{{.Os}}/{{.Architecture}} {{.Id}}", tag)
    platform, identifier = info.split()
    if platform != "linux/amd64" or not re.fullmatch(r"sha256:[a-f0-9]{64}", identifier):
        raise ValueError("Expected Linux amd64 image")
    return identifier


def tags(project):
    if not re.fullmatch(r"[a-z0-9][a-z0-9_-]{0,62}", project):
        raise ValueError("Invalid Compose project")
    return {service: f"{project}-{service}:latest" for service in SERVICES}


def export(folder, project):
    names = tags(project)
    ids = {key: inspect(tag) for key, tag in names.items()}
    if folder.exists():
        raise FileExistsError(folder)
    with tempfile.TemporaryDirectory(dir=folder.parent) as tmp:
        root = Path(tmp)
        archive = root/"images.tar"
        docker("image", "save", "--output", str(archive), *names.values())
        manifest = dict(version=VERSION, project=project, images=ids, sha256=digest(archive))
        (root/"images.json").write_text(json.dumps(manifest, sort_keys=True))
        root.rename(folder)
    return digest(folder/"images.json")


def install(folder, checksum):
    path = folder/"images.json"
    if path.stat().st_size > 8192 or digest(path) != checksum:
        raise ValueError("Manifest checksum mismatch")
    data = json.loads(path.read_bytes())
    names = tags(data["project"])
    if data["version"] != VERSION or set(data["images"]) != set(names):
        raise ValueError("Incompatible version or services")
    archive = folder/"images.tar"
    if digest(archive) != data["sha256"]:
        raise ValueError("Archive checksum mismatch")
    existing = set(docker("image", "ls", "--format", "{{.Repository}}:{{.Tag}}").splitlines())
    for service, tag in names.items():
        if tag in existing and inspect(tag) != data["images"][service]:
            raise ValueError("Conflicting local image: " + tag)
    docker("image", "load", "--input", str(archive))
    if {key: inspect(tag) for key, tag in names.items()} != data["images"]:
        raise ValueError("Image verification failed")
    return data["project"]


if __name__ == "__main__":
    parser = argparse.ArgumentParser(description=__doc__)
    parser.add_argument("folder", type=Path)
    mode = parser.add_mutually_exclusive_group(required=True)
    mode.add_argument("--export-project")
    mode.add_argument("--install-checksum")
    args = parser.parse_args()
    if args.export_project is not None:
        print(export(args.folder, args.export_project))
    else:
        print(install(args.folder, args.install_checksum))
