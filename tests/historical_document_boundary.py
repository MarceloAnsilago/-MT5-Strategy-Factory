"""Exact exception for the authorized e026a1e documentary closure; tests only."""
from hashlib import sha256
from pathlib import Path
import subprocess

ROOT=Path(__file__).resolve().parents[1]
REVISION='e026a1e1455232de6a33ddf930fca6523d484c71'
DOCUMENT='docs/research/RESEARCH_STATUS.md'
SHA256_LF='b95d35f1c53c8abf1903990f4f9b3529250f6a694b735502ebe44c1c95e55ca2'


def exclude_authorized_document(changed,root=ROOT):
    """Exclude only the exact approved bytes, never a future modification/path."""
    approved=subprocess.check_output(['git','show',REVISION+':'+DOCUMENT],cwd=ROOT).replace(b'\r\n',b'\n')
    current=(root/DOCUMENT).read_bytes().replace(b'\r\n',b'\n')
    assert sha256(approved).hexdigest()==SHA256_LF,'documentary revision/hash mismatch'
    assert current==approved,'unauthorized RESEARCH_STATUS.md modification'
    return [path for path in changed if path!=DOCUMENT]
