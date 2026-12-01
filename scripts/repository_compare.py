"""Statically inspect public GitHub Terraform repositories without executing them."""
import io
import json
import re
import stat
import urllib.request
import zipfile

URL = re.compile(r"https://github\.com/([A-Za-z0-9_.-]+)/([A-Za-z0-9_.-]+?)(?:\.git)?/?$")
MAX_ARCHIVE = 20 * 1024 * 1024
MAX_TOTAL = 16 * 1024 * 1024
MAX_FILE = 1024 * 1024
MAX_FILES = 1000


def fetch(url, limit):
    request = urllib.request.Request(url, headers={"User-Agent": "terra-diagram-static-inspector",
                                                   "Accept": "application/vnd.github+json"})
    with urllib.request.urlopen(request, timeout=30) as response:
        data = response.read(limit + 1)
    if len(data) > limit:
        raise ValueError(f"download exceeds {limit} bytes")
    return data


def inventory(url):
    match = URL.fullmatch(url)
    if not match or any(part in (".", "..") for part in match.groups()):
        raise ValueError("expected https://github.com/OWNER/REPOSITORY")
    owner, repo = match.groups()
    metadata = json.loads(fetch(f"https://api.github.com/repos/{owner}/{repo}", 1024 * 1024))
    if metadata.get("private") is not False:
        raise ValueError("only public repositories are supported")
    commit = json.loads(fetch(f"https://api.github.com/repos/{owner}/{repo}/commits/HEAD", 1024 * 1024))
    sha = commit.get("sha", "")
    if not re.fullmatch(r"[a-f0-9]{40}", sha):
        raise ValueError("GitHub returned an invalid commit SHA")
    archive = fetch(f"https://codeload.github.com/{owner}/{repo}/zip/{sha}", MAX_ARCHIVE)
    result = inspect_zip(archive)
    return {"repository": f"{owner}/{repo}", "commit": sha, **result}


def inspect_zip(data):
    import hcl2
    from lark.exceptions import LarkError

    modules, resources, skipped = [], [], []
    seen, total, count = set(), 0, 0
    with zipfile.ZipFile(io.BytesIO(data)) as archive:
        for info in archive.infolist():
            path = info.filename.split("/", 1)
            if len(path) != 2 or not path[1] or info.is_dir():
                continue
            name = path[1]
            if not (name.endswith(".tf") or name.endswith(".tf.json")):
                continue
            if name in seen or name.startswith("/") or any(p in ("", ".", "..") for p in name.split("/")):
                raise ValueError(f"invalid or duplicate archive path: {name}")
            seen.add(name)
            if stat.S_ISLNK(info.external_attr >> 16):
                raise ValueError(f"Terraform file is a symlink: {name}")
            count += 1
            total += info.file_size
            if count > MAX_FILES or info.file_size > MAX_FILE or total > MAX_TOTAL:
                raise ValueError("Terraform source exceeds inspection limits")
            if name.endswith(".tf.json"):
                skipped.append(name)
                continue
            try:
                document = hcl2.loads(archive.read(info).decode("utf-8"))
            except (UnicodeDecodeError, LarkError, ValueError) as exc:
                raise ValueError(f"cannot parse {name}: {exc}") from exc
            for block in document.get("module", []):
                for module_name, attrs in block.items():
                    modules.append({"file": name, "name": module_name, "source": attrs.get("source"),
                                    "version": attrs.get("version")})
            for block in document.get("resource", []):
                for typ, declarations in block.items():
                    for resource_name in declarations:
                        resources.append({"file": name, "address": f"{typ}.{resource_name}"})
    return {"modules": sorted(modules, key=lambda x: (x["file"], x["name"])),
            "resources": sorted(resources, key=lambda x: (x["file"], x["address"])),
            "skipped_tf_json": sorted(skipped)}


def compare(left, right):
    def sources(item):
        return {str(module["source"]) for module in item["modules"]}

    def types(item):
        return {resource["address"].split(".")[0] for resource in item["resources"]}

    left_sources, right_sources = sources(left), sources(right)
    left_types, right_types = types(left), types(right)
    recommendations = []
    for item in (left, right):
        for module in item["modules"]:
            source, version = module["source"], module["version"]
            if isinstance(source, str) and not source.startswith(("./", "../", "git::", "https://")) and not version:
                recommendations.append(f"{item['repository']}:{module['file']} module {module['name']}: review version pinning for {source}")
        if item["skipped_tf_json"]:
            recommendations.append(f"{item['repository']}: manually review skipped .tf.json files")
    return {"repositories": [left, right],
            "module_sources": {"common": sorted(left_sources & right_sources),
                               "only_left": sorted(left_sources - right_sources),
                               "only_right": sorted(right_sources - left_sources)},
            "resource_types": {"common": sorted(left_types & right_types),
                               "only_left": sorted(left_types - right_types),
                               "only_right": sorted(right_types - left_types)},
            "recommendations": recommendations,
            "limitations": "Static inventory only; modules are not downloaded, evaluated or checked for equivalence."}
