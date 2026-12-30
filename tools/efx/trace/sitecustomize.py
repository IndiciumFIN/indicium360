"""Loaded only when runtime_coverage puts this folder on PYTHONPATH: records called functions."""
import atexit
import json
import os
import sys
import threading

_OUT = os.environ.get('EFX_TRACE_DIR')
_ROOT = os.environ.get('EFX_TRACE_ROOT')

if _OUT and _ROOT:
    _seen = set()

    def _profile(frame, event, _arg):
        if event == 'call':
            code = frame.f_code
            _seen.add((code.co_filename, code.co_firstlineno))

    @atexit.register
    def _dump():
        sys.setprofile(None)
        rows = []
        for name, line in list(_seen):
            path = os.path.realpath(name)
            if path.startswith(_ROOT + os.sep):
                rows.append([os.path.relpath(path, _ROOT).replace(os.sep, '/'), line])
        with open(os.path.join(_OUT, f'{os.getpid()}-{os.urandom(4).hex()}.json'), 'w', encoding='utf-8') as handle:
            json.dump(rows, handle)

    threading.setprofile(_profile)
    sys.setprofile(_profile)
