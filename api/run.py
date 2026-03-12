# Point d'entrée de l'application Flask.
#
# Ce fichier sert deux usages :
#   1. Démarrage direct en développement : `python api/run.py`
#   2. Référence WSGI pour gunicorn en production :
#      `gunicorn api.run:app --workers 4 --bind 0.0.0.0:8000`
#
# On ne démarre pas le serveur de développement Flask avec gunicorn
# (le bloc `if __name__` est ignoré dans ce cas).
import logging
import re
from datetime import datetime

from api import create_app
from api.config import Config

# ── Logging Werkzeug coloré ──────────────────────────────────────────────────

_R   = '\x1b[0m'
_DIM = '\x1b[2m'
_BOLD= '\x1b[1m'

_METHOD_COLOR = {
    'GET':    '\x1b[38;5;75m',
    'POST':   '\x1b[38;5;82m',
    'PUT':    '\x1b[38;5;220m',
    'PATCH':  '\x1b[38;5;214m',
    'DELETE': '\x1b[38;5;203m',
}
_STATUS_COLOR = {
    '2': '\x1b[38;5;82m',
    '3': '\x1b[38;5;75m',
    '4': '\x1b[38;5;203m',
    '5': '\x1b[38;5;196m',
}

_REQUEST_RE = re.compile(r'"(\w+) ([^ ]+) HTTP/[\d.]+" (\d+)')


class _WerkzeugFormatter(logging.Formatter):
    def format(self, record):
        msg = record.getMessage()
        m = _REQUEST_RE.search(msg)
        if m:
            method, path, status = m.groups()
            mc = _METHOD_COLOR.get(method, '')
            sc = _STATUS_COLOR.get(status[0], '')
            ts = datetime.now().strftime('%H:%M:%S')
            return f'{_DIM}{ts}{_R} {mc}{method:<7}{_R} {path} {sc}{status}{_R}'
        return msg


class _SuppressNoise(logging.Filter):
    _NOISE = (
        'development server',
        'CTRL',
        'Debugger',
        'Restarting with stat',
        'Serving Flask',
        'Debug mode',
        'Running on',
    )

    def filter(self, record):
        msg = record.getMessage()
        return not any(n in msg for n in self._NOISE)


def _configure_werkzeug_log() -> None:
    log = logging.getLogger('werkzeug')
    log.handlers.clear()
    handler = logging.StreamHandler()
    handler.setFormatter(_WerkzeugFormatter())
    log.addHandler(handler)
    log.addFilter(_SuppressNoise())
    log.propagate = False


_configure_werkzeug_log()

# ── Application ──────────────────────────────────────────────────────────────

# L'objet `app` est créé au niveau module pour que gunicorn puisse l'importer
# sans passer par le bloc `__main__`.
app = create_app()

if __name__ == "__main__":
    port = Config.API_PORT
    print(f'\x1b[38;5;87m\x1b[1m  API\x1b[0m  \x1b[2mhttp://localhost:{port}\x1b[0m')
    app.run(host=Config.API_HOST, port=port, debug=Config.DEBUG)
