"""Exercise an isolated copy without credentials, model cache or database."""

import json
import os
import shutil
import subprocess
import sys
import tempfile
from pathlib import Path

from src.config import REPORT, ROOT, save

CHECK = r"""
from streamlit.testing.v1 import AppTest
from src.config import ROOT,STORE,read,save,timestamp
from src.retrieval.store import open_index,client
import time
def run():
    at=AppTest.from_file(str(ROOT/'app.py'),default_timeout=900).run()
    assert not at.exception and at.chat_input, [x.value for x in at.error]
    return at
start=time.perf_counter()
assert not STORE.exists() and not (ROOT/'.cache/models').exists()
at=run()
info,docs,col=open_index("aishe")
elapsed=time.perf_counter()-start
print('Cold start',elapsed,col.count(),flush=True)
assert col.count()==len(docs)==13784
at.run()
at.run()
assert read(STORE/'aishe/manifest.json')['collection']==info['collection']
at.chat_input[0].set_value("How many colleges were in Kerala in 2021-22?").run()
out=at.session_state['history']['aishe'][-1]
assert out['status']=='supported' and '1463 colleges' in out['answer']
result=dict(timestamp=timestamp(),cold_seconds=round(elapsed,2),vectors=col.count(),warm_reuse=True,answer=out['answer'],model_files=len(list((ROOT/'.cache/models').rglob('model.safetensors'))))
save(ROOT/'result.json',result)
print(result,flush=True)
"""
if __name__ == "__main__":
    (ROOT / ".cache").mkdir(exist_ok=True)
    base = Path(tempfile.mkdtemp(dir=ROOT / ".cache", prefix="startup-"))
    print(base, flush=True)
    for name in ("src", "scripts", "data/raw", ".streamlit"):
        shutil.copytree(
            ROOT / name,
            base / name,
            ignore=shutil.ignore_patterns("__pycache__", "secrets.toml"),
        )
    for name in ("models.json", "model_files.json", "app.py"):
        shutil.copyfile(ROOT / name, base / name)
    env = {
        k: v
        for k, v in os.environ.items()
        if not k.endswith("_API_KEY") and k not in ("PYTHONPATH", "HF_HOME")
    }
    env.update(DEFAULT_PROVIDER="Local extractive", HF_HOME=str(base / ".cache/hf"))
    subprocess.run([sys.executable, "-c", CHECK], cwd=base, env=env, check=True)
    save(REPORT / "cloud_startup.json", json.loads((base / "result.json").read_text()))
