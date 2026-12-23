# Astra XO by JazzBuzz (https://github.com/jazzbuzz/astraxo-gta6-save-editor) - Discord: https://discord.gg/vmpcVMerAN
# GPL-3.0 with the additional terms in NOTICE.md: whoever copies this keeps these two lines.
"""Get a per-installation GarlicSaves worker key (device authorization, same flow as GarlicTransfer v0.4.0).

GarlicSaves revoked the shared key; each installation now asks for its own key and the user approves it once
in the browser with their GarlicSaves account. The key is saved as `workerKey` in the app's config.json.
"""
import json, os, subprocess, sys, time
from pathlib import Path

SERVER = 'https://garlicsaves.com'
CONFIG = Path.home() / 'GTA6SaveEditor' / 'config.json'      # same folder as the app's data (see app.DATA)


def _post(path, body):
    """POST JSON with curl, like the rest of the app does."""
    r = subprocess.run(['curl', '-sS', '-m', '30', '-X', 'POST', '-H', 'Content-Type: application/json', '-H', 'Accept: application/json',
                        '--data-binary', json.dumps(body), '-w', '\n%{http_code}', SERVER + path], capture_output=True, timeout=40)
    out, _, code = r.stdout.decode('utf-8', 'replace').rpartition('\n')
    try:
        return int(code or 0), json.loads(out or '{}')
    except ValueError:
        return int(code or 0), {'error': out[:200]}


def main():
    st, c = _post('/api/v1/device/code', {'name': 'GTA6 Save Editor'})
    if st >= 300 or not c.get('device_code'):
        sys.exit('could not start authorization: %s %s' % (st, c))
    url = c.get('verification_uri_complete') or c['verification_uri']
    print('CODE', c['user_code'], flush=True)
    print('URL', url, flush=True)
    print('Approve this code in the browser page that just opened (sign in to GarlicSaves if asked). Waiting...', flush=True)
    if url.startswith('https://garlicsaves.com/'):
        import webbrowser
        webbrowser.open(url)
    deadline = time.time() + 600
    while time.time() < deadline:
        time.sleep(max(3, int(c.get('interval') or 3)))
        st, r = _post('/api/v1/device/token', {'device_code': c['device_code']})
        if st in (202, 429):
            continue
        if st >= 300 or r.get('status') != 'authorized' or not r.get('worker_key'):
            sys.exit('authorization failed: %s %s' % (st, r.get('error') or r.get('status')))
        cfg = json.loads(CONFIG.read_text('utf-8')) if CONFIG.exists() else {}
        cfg.update(workerKey=r['worker_key'], installationId=r.get('installation_id', ''), authorizedUser=r.get('username', ''))
        CONFIG.parent.mkdir(parents=True, exist_ok=True)
        CONFIG.write_text(json.dumps(cfg, indent=2), 'utf-8')
        print('AUTHORIZED as', r.get('username', '?'), '- key saved to', CONFIG, flush=True)
        return
    sys.exit('authorization expired; run again')


if __name__ == '__main__':
    main()
