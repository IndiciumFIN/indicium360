"""Shared checks for private desktop evidence. Reads only within an external root."""
import hashlib
import re
from pathlib import Path
from catalog import ROOT, require


def attachment(folder,row):
    key=row['Caso ID']
    name=row['Arquivo evidência']
    require(isinstance(name,str) and re.fullmatch(re.escape(key)+r'(?:\.[a-zA-Z0-9]{1,10})?',name),key)
    path=folder/name
    require(not path.is_symlink() and path.is_file(),key)
    target=path.resolve(strict=True)
    require(target.parent==folder and not target.is_relative_to(ROOT),key)
    require(0<target.stat().st_size<=20971520,key)
    with target.open('rb') as f:
        require(hashlib.file_digest(f,'sha256').hexdigest()==row['SHA256'].lower(),key)
