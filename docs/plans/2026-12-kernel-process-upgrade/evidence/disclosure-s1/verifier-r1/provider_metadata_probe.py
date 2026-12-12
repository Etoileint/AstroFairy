from __future__ import annotations
import importlib.metadata
import json
import sys
import tomllib
from pathlib import Path
image=Path(".evaluation/kernel-process/afkg-disclosure-s1-next/verifier-r1/source-image-v3")
project=tomllib.loads((image/"pyproject.toml").read_text())
pins={value.split("==")[0]:value.split("==")[1]for value in project["project"]["dependencies"]}
for line in(image/"requirements-dev.lock").read_text().splitlines():
    line=line.strip()
    if line and not line.startswith("#"):
        name,version=line.split("==");pins[name]=version
actual={name:importlib.metadata.version(name)for name in pins}
assert actual==pins,(actual,pins)
source=(image/"skills/fairy/scripts/astrofairy/_version.py").read_text()
import ast
version=next(ast.literal_eval(n.value)for n in ast.parse(source).body if isinstance(n,ast.Assign)and any(isinstance(t,ast.Name)and t.id=="__version__"for t in n.targets))
assert importlib.metadata.version("astrofairy")==version
assert not any(n=="astrofairy"or n.startswith("astrofairy.")for n in sys.modules)
print(json.dumps({"python":sys.version,"package_metadata_version":importlib.metadata.version("astrofairy"),"source_version":version,"checked_exact_pins":actual,"product_imported":False},indent=2))
