#!/usr/bin/env python3
"""Run test/_test_calib.html headless, drive the whole calibration wizard
with the fake pad, then print the resulting key map and the rendered state.

Usage:  python3 test/run_regression.py [wait_seconds]
Needs:  pip install websocket-client
Env:    CHROME=/path/to/chrome  (auto-detected for macOS / Linux / Windows)
"""
import json, subprocess, tempfile, time, urllib.request, sys, os
import websocket

HERE = os.path.dirname(os.path.abspath(__file__))

def find_chrome():
    cands = [os.environ.get('CHROME'),
        '/Applications/Google Chrome.app/Contents/MacOS/Google Chrome',
        '/Applications/Chromium.app/Contents/MacOS/Chromium',
        '/usr/bin/google-chrome', '/usr/bin/chromium', '/usr/bin/chromium-browser',
        r'C:\Program Files\Google\Chrome\Application\chrome.exe']
    for c in cands:
        if c and os.path.exists(c):
            return c
    sys.exit('Chrome not found — set CHROME=/path/to/chrome')

CHROME = find_chrome()
PORT = 9333
URL = 'file://' + os.path.join(HERE, '_test_calib.html')
WAIT = float(sys.argv[1]) if len(sys.argv) > 1 else 26

prof = tempfile.mkdtemp(prefix='pcal-')
proc = subprocess.Popen([CHROME, '--headless=new', f'--remote-debugging-port={PORT}',
    f'--user-data-dir={prof}', '--window-size=1280,900', '--no-sandbox',
    '--disable-setuid-sandbox', '--no-first-run', '--no-default-browser-check',
    '--remote-allow-origins=*', '--allow-file-access-from-files',
    '--disable-background-timer-throttling', '--disable-backgrounding-occluded-windows',
    '--disable-renderer-backgrounding', '--disable-features=CalculateNativeWinOcclusion',
    'about:blank'],
    stdout=subprocess.DEVNULL, stderr=subprocess.DEVNULL)

def wsurl():
    for _ in range(60):
        try:
            with urllib.request.urlopen(f'http://127.0.0.1:{PORT}/json/list', timeout=1) as r:
                ts = json.loads(r.read())
            pg = [t for t in ts if t.get('type') == 'page']
            if pg: return pg[0]['webSocketDebuggerUrl']
        except Exception: pass
        time.sleep(0.3)
    raise RuntimeError('chrome not ready')

ws = websocket.create_connection(wsurl(), timeout=90)
mid = [0]
def send(method, **params):
    mid[0] += 1
    ws.send(json.dumps({'id': mid[0], 'method': method, 'params': params}))
    while True:
        m = json.loads(ws.recv())
        if m.get('id') == mid[0]:
            return m.get('result', {})

send('Page.enable'); send('Runtime.enable')
send('Emulation.setFocusEmulationEnabled', enabled=True)
send('Page.navigate', url=URL)
send('Page.bringToFront')
time.sleep(WAIT)
res = send('Runtime.evaluate', expression="document.body.getAttribute('data-result')", returnByValue=True)
val = res.get('result', {}).get('value')
print(val if val else 'NO RESULT')
res2 = send('Runtime.evaluate', expression="document.body.getAttribute('data-verify')", returnByValue=True)
print('VERIFY', res2.get('result', {}).get('value'))
ws.close(); proc.terminate()
