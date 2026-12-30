# -*- coding: utf-8 -*-
# SPDX-License-Identifier: LGPL-2.1-only
"""Build a source-included NetEase import archive with Python 2.7 or 3."""
from __future__ import print_function
import hashlib
import json
import os
import zipfile

ROOT = os.path.dirname(os.path.dirname(os.path.abspath(__file__)))
SRC = os.path.join(ROOT, 'src')
TOP = ('mod_description.txt', 'studio.json', 'world_behavior_packs.json', 'world_resource_packs.json')
EXTENSIONS = ('.txt', '.py', '.json', '.png')
PACKS = ('behavior_pack_wawla', 'resource_pack_wawla')
LICENSE_HASH = '20c17d8b8c48a600800dfd14f95d5cb9ff47066a9641ddeab48dc54aec96e331'


def read(path):
    with open(path, 'rb') as stream:
        return stream.read()


def require(ok, message):
    if not ok:
        raise ValueError(message)


def content():
    files = {}
    for base, folders, names in os.walk(SRC):
        for folder in list(folders):
            if folder == '__pycache__':
                folders.remove(folder)
                continue
            require(not os.path.islink(os.path.join(base, folder)), 'Unexpected linked folder '+folder)
        for name in names:
            if name.endswith(('.pyc','.pyo')) or name in ('Thumbs.db', '.DS_Store', 'desktop.ini'):
                continue
            path = os.path.join(base, name)
            key = os.path.relpath(path, SRC).replace(os.sep, '/')
            allowed = key in TOP or (key.split('/')[0] in PACKS and name.endswith(EXTENSIONS))
            require(allowed and not os.path.islink(path) and not name.startswith('.'), 'Unexpected source file '+key)
            data = read(path)
            if name.endswith('.json'):
                json.loads(data.decode('utf-8-sig'))
            if name.endswith('.py'):
                require(b'SPDX-License-Identifier: LGPL-2.1-only' in data, 'Missing license in '+key)
                require(b'WawlaScripts/' in key.encode('utf8') and b'[JQA]' not in data and b'[SQA]' not in data,
                        'Unexpected scripts in '+key)
            if name.endswith('.png'):
                require(data.startswith(b'\x89PNG\r\n\x1a\n'), 'Invalid PNG '+key)
            files[key] = data
    require(set(TOP).issubset(files), 'Missing project metadata')
    return files


def version_of(files):
    license_text, notice = read(os.path.join(ROOT,'LICENSE')), read(os.path.join(ROOT,'NOTICE.txt'))
    require(hashlib.sha256(license_text).hexdigest()==LICENSE_HASH, 'License differs from the upstream copy')
    versions, ids = set(), set()
    for pack in PACKS:
        require(files[pack+'/LICENSE.txt']==license_text and files[pack+'/NOTICE.txt']==notice,
                'Update license or credits in '+pack)
        meta = json.loads(files[pack+'/manifest.json'].decode('utf8'))
        header = meta['header']
        refs = json.loads(files['world_'+pack.split('_')[0]+'_packs.json'].decode('utf8'))
        require(len(refs)==1 and refs[0]['pack_id']==header['uuid'], 'Wrong world pack reference')
        versions.add(tuple(refs[0]['version']))
        for row in [header]+meta['modules']:
            require(row['uuid'] not in ids, 'Duplicate UUID')
            ids.add(row['uuid'])
            versions.add(tuple(row['version']))
    require(len(versions)==1, 'Inconsistent versions')
    version = '.'.join(map(str, versions.pop()))
    require(('tree/v'+version).encode('ascii') in notice, 'Check the versioned source link')
    require(("VERSION = '"+version+"'").encode('ascii') in files[PACKS[0]+'/WawlaScripts/config.py'],
            'Update the script version')
    for required in ('behavior_pack_wawla/WawlaScripts/modMain.py','resource_pack_wawla/ui/wawla.json',
                     'resource_pack_wawla/ui/wawla_settings.json','resource_pack_wawla/ui/_ui_defs.json'):
        require(required in files, 'Missing '+required)
    return version


def build():
    files = content()
    version = version_of(files)
    dest = os.path.join(ROOT,'dist')
    if not os.path.isdir(dest):
        os.makedirs(dest)
    path = os.path.join(dest, 'Wawla-NetEase-'+version+'.zip')
    with zipfile.ZipFile(path,'w') as archive:
        for key in sorted(files):
            info = zipfile.ZipInfo(key, (2026,12,31,0,0,0))
            info.compress_type = zipfile.ZIP_DEFLATED
            info.create_system = 3
            info.external_attr = 0o100644 << 16
            archive.writestr(info,files[key])
    with zipfile.ZipFile(path) as archive:
        require(archive.testzip() is None and sorted(archive.namelist())==sorted(files),'Archive inventory mismatch')
        for key, data in files.items():
            require(archive.read(key)==data,'Archive content mismatch for '+key)
    print('%s (%d files)' % (os.path.basename(path),len(files)))
    print('SHA-256 '+hashlib.sha256(read(path)).hexdigest())


if __name__ == '__main__':
    build()
