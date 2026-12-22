"""Pinned model downloads and integrity checks for the optional IEUM edition."""
import hashlib
import json
from pathlib import Path
import shutil
import sys
import subprocess
import tempfile
import urllib.request

ROOT = Path(__file__).resolve().parents[1]
INDEX = ROOT / 'ieum' / 'index'
MULTI_REV = '614241f622f53c4eeff9890bdc4f31cfecc418b3'
NLLB_REV = '261c31d1a5732c67cdd16d80e8d6088507c7ccea'
MULTI = ROOT / 'data' / 'ieum' / MULTI_REV
NLLB = ROOT / 'data' / 'ieum' / NLLB_REV
MODELS = [
    (MULTI, 'intfloat/multilingual-e5-small', {
        'onnx/model.onnx': 'ca456c06b3a9505ddfd9131408916dd79290368331e7d76bb621f1cba6bc8665',
        'onnx/tokenizer.json': '0b44a9d7b51c3c62626640cda0e2c2f70fdacdc25bbbd68038369d14ebdf4c39'}),
    (NLLB, 'Xenova/nllb-200-distilled-600M', {
        'tokenizer.json': '8ac789ad7dabea44d41537822d48c516ba358374c51813e2cba78c006e150c94',
        'onnx/encoder_model_quantized.onnx': '5cde664eacba07a62f198857ec6c06e09572b1ebb77c8137f1fa99ac604a3a28',
        'onnx/decoder_model_quantized.onnx': 'ddea619b640379609719becf91a488c5e6ce4c4b2052efbb5388edaed465a552'})
]

def valid(path, digest):
    if not path.is_file():
        return False
    with path.open('rb') as f:
        return hashlib.file_digest(f, 'sha256').hexdigest() == digest

def install(folder, repo, files, download):
    for remote, digest in files.items():
        dest = folder / Path(remote).name
        if valid(dest, digest):
            continue
        if not download:
            raise RuntimeError(f'Missing or damaged {dest.name}. Run python run.py --ieum --check without --offline.')
        folder.mkdir(parents=True, exist_ok=True)
        url = f'https://huggingface.co/{repo}/resolve/{folder.name}/{remote}?download=true'
        print('Downloading and verifying', repo, remote, flush=True)
        with tempfile.TemporaryDirectory(dir=folder) as tmp:
            path = Path(tmp) / dest.name
            curl = shutil.which('curl')
            if curl:
                progress = '--progress-bar' if sys.stderr.isatty() else '--silent'
                subprocess.run([curl,'--proto','=https','-fSL',progress,'--retry','3','--max-time','1200','-o',str(path),url],check=True)
            else:
                with urllib.request.urlopen(url,timeout=120) as source, path.open('wb') as out:
                    shutil.copyfileobj(source,out)
            if not valid(path,digest):
                raise RuntimeError(f'Incorrect checksum for {remote}. Download rejected.')
            path.replace(dest)

def setup(download=False):
    manifest = json.loads((INDEX/'manifest.json').read_bytes())
    for name, digest in manifest['files'].items():
        if not valid(INDEX/name,digest):
            raise RuntimeError(f'IEUM snapshot damaged or missing at {name}. Restore the file from Git.')
    for entry in MODELS:
        install(*entry,download)
