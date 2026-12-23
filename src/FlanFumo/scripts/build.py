"""Build the IAS pet in an empty output directory using the two original archives."""
import argparse
import hashlib
import json
import os
from pathlib import Path
import shutil
import struct
import subprocess
from zipfile import ZipFile

STEM = '9ba626afa44a3aa3.patch_0'


def require_hash(data, expected):
    if hashlib.sha256(data).hexdigest() != expected:
        raise ValueError("Source version mismatch. The bone and patch offsets depend on the input version.")
    return data


def main():
    parser = argparse.ArgumentParser(description=__doc__)
    for arg in ('vrm-zip', 'pet-zip', 'ias-tools', 'texconv', 'out'):
        parser.add_argument('--' + arg, required=True, type=Path)
    args = parser.parse_args()
    tools = args.ias_tools.resolve()
    exe = args.texconv.resolve()
    out = args.out.resolve()
    if not (tools / 'pack_mod.py').is_file() or not exe.is_file():
        parser.error('Supply the IAS tools directory and path to texconv.exe')
    out.mkdir(parents=True, exist_ok=True)
    if any(out.iterdir()):
        parser.error('Select an empty output directory')

    with ZipFile(args.vrm_zip) as z:
        vrm, = [n for n in z.namelist() if n.lower().endswith('.vrm')]
        model = require_hash(z.read(vrm), '6bf6c275759fbb046f72716ba5c6ed8d2077548184d8c96180eb482890635b10')
    with ZipFile(args.pet_zip) as z:
        patch = require_hash(z.read(STEM), '53d80fafd3a8177516341024cfa16aa485db5a277e70fd646b4e5d4ca9c412c1')
        gpu = require_hash(z.read(STEM + '.gpu_resources'), 'f9d55bf5737ab9f67cb7279f05506ccca87812768057d8f61222b43a6e71e6a8')

    os.environ['IAS_TOOLS'] = str(tools)
    icon = Path(__file__).resolve().parents[1] / 'icon.png'
    os.chdir(out)
    shutil.copyfile(icon, 'icon.png')
    Path('flan.vrm').write_bytes(model)
    size, = struct.unpack_from('<I', model, 12)
    Path('vrm.json').write_bytes(model[20:20 + size])
    Path('ref').mkdir()
    Path('lua').mkdir()
    Path('ref', STEM).write_bytes(patch)
    Path('ref', STEM + '.gpu_resources').write_bytes(gpu)
    types, count = struct.unpack_from('<II', patch, 4)
    resources = []
    for i in range(count):
        row = struct.unpack_from('<7Q6I', patch, 72 + 32 * types + i * 80)
        resources.append(dict(id=f'{row[0]:016x}', main_offset=row[2], main_size=row[7],
                              gpu_offset=row[4], gpu_size=row[9]))
        if row[1] == 0xa14e8dfa2cd117e2:
            Path('lua', 'pet.lua').write_bytes(patch[row[2]+8:row[2]+row[7]])
    Path('ref.json').write_text(json.dumps(dict(resources=resources)), encoding='utf8')
    from base import view
    Path('color.png').write_bytes(view(0))
    subprocess.run([str(exe), '-nologo', '-nogpu', '-f', 'BC7_UNORM_SRGB', '-srgb',
                    '-dx10', 'color.png'], check=True)
    from package import create
    create()


if __name__ == '__main__':
    main()
