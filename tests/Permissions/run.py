#!/usr/bin/env python3
"""usage: run.py HOST [GROUP...]   steers the test browser on a phone and tries to get a page into a process that may do more than the page

The phone needs the Permissions Test app, the level tool (tests/Permissions/level.c) and root over ssh as HOST."""
import http.server, json, os, plistlib, queue, re, signal, ssl, subprocess, sys, tempfile, threading, time, urllib.parse

HERE = os.path.dirname(os.path.abspath(__file__))
HOST = sys.argv[1]
ENGINE = os.environ.get("ENGINE", "176c000")
APP = "moe.waru.tsumugi.permissions"
WEBGL, VOICE, VIDEO = 4, 8, 16
ALL = 3 | WEBGL | VOICE | VIDEO
STANDARD = WEBGL | VOICE | VIDEO
MOVE = int(os.environ.get("MOVE", 0))  # moves the ports on the Mac, so that two phones can be tested at once

commands, answers = queue.Queue(), queue.Queue()


class Control(http.server.BaseHTTPRequestHandler):
    protocol_version = "HTTP/1.1"

    def reply(self, data):
        self.send_response(200)
        self.send_header("Content-Length", str(len(data)))
        self.end_headers()
        self.wfile.write(data)

    def do_GET(self):
        self.reply(json.dumps(commands.get()).encode())

    def do_POST(self):
        answers.put(json.loads(self.rfile.read(int(self.headers["Content-Length"]))))
        self.reply(b"{}")

    def log_message(self, *arguments):
        pass


class Pages(http.server.BaseHTTPRequestHandler):
    protocol_version = "HTTP/1.1"

    def do_GET(self):
        address = urllib.parse.urlparse(self.path)
        query = dict(urllib.parse.parse_qsl(address.query))
        agent = self.headers.get("User-Agent", "")
        code, kind, extra, text = 200, "text/html", {}, ""

        if address.path == "/redirect":
            code, extra = 302, {"Location": query["to"]}
        elif address.path == "/page.js":
            kind, text = "text/javascript", open(f"{HERE}/page.js").read()
        elif address.path == "/shared.js":
            kind, text = "text/javascript", f"const sent = {json.dumps(agent)}; importScripts('/page.js'); onconnect = e => e.ports[0].postMessage({{ ...traits(), sent }}); onmessage = () => postMessage({{ ...traits(), sent }});"
        elif address.path == "/service.js":
            kind, text = "text/javascript", f"const sent = {json.dumps(agent)}; importScripts('/page.js'); onmessage = e => e.source.postMessage({{ ...traits(), sent, ms: loop() }}); onactivate = e => e.waitUntil(clients.claim());"
        else:
            if "opener-policy" in query:
                extra["Cross-Origin-Opener-Policy"] = query["opener-policy"]
            meta = f'<meta http-equiv="refresh" content="0;url={query["meta"]}">' if "meta" in query else ""
            frame = f'<iframe id="frame" src="{query["frame"]}"></iframe>' if "frame" in query else ""
            frame += f'<script>open("{query["open"]}")</script>' if "open" in query else ""
            text = f'<!doctype html><html data-agent="{agent}"><meta name="viewport" content="width=device-width">{meta}<title>{self.headers.get("Host")}</title><script src="/page.js"></script><h1>{self.headers.get("Host")}</h1>{frame}'

        data = text.encode()
        self.send_response(code)
        self.send_header("Content-Type", kind)
        self.send_header("Content-Length", str(len(data)))
        for name, value in extra.items():
            self.send_header(name, value)
        self.end_headers()
        self.wfile.write(data)

    def do_POST(self):
        self.rfile.read(int(self.headers["Content-Length"]))
        self.do_GET()

    def log_message(self, *arguments):
        pass


def serve(port, handler, context=None):
    server = http.server.ThreadingHTTPServer(("127.0.0.1", port), handler)
    server.daemon_threads = True
    if context:
        server.socket = context.wrap_socket(server.socket, server_side=True, do_handshake_on_connect=False)
    threading.Thread(target=server.serve_forever, daemon=True).start()


def certificate(folder):
    names = ",".join(f"DNS:{name},DNS:*.{name}" for name in ("localtest.me", "lvh.me"))
    subprocess.run(["openssl", "req", "-x509", "-newkey", "rsa:2048", "-nodes", "-days", "30", "-subj", "/CN=localtest.me", "-addext", f"subjectAltName={names}", "-keyout", f"{folder}/key.pem", "-out", f"{folder}/cert.pem"], check=True, capture_output=True)
    context = ssl.SSLContext(ssl.PROTOCOL_TLS_SERVER)
    context.load_cert_chain(f"{folder}/cert.pem", f"{folder}/key.pem")
    return context


def phone(command, text=None):
    result = subprocess.run(["ssh", HOST, command], input=text, capture_output=True, text=True, timeout=60)
    return result.stdout


# Rootless jailbreaks keep everything below this folder.
ROOT = phone("[ -d /var/jb/usr/lib/tsumugi ] && echo /var/jb").strip()


def ask(do, view="main", **more):
    commands.put({"do": do, "view": view, **more})
    return answers.get(timeout=60)


def script(code, view="main"):
    answer = ask("script", view, code=code)
    if "error" in answer:
        raise RuntimeError(answer["error"])
    return answer["value"]


def views():
    return ask("views")["views"]


def wait(view, address, seconds=20):
    end = time.time() + seconds
    while time.time() < end:
        shown = views().get(view)
        if shown and shown["address"].startswith(address) and not shown["loading"]:
            return shown
        time.sleep(0.25)
    raise RuntimeError(f"{view} is at {shown and shown['address']}, not {address}; {ask('views')['endings'][-2:]}")


def go(address, view="main"):
    if view not in views():
        ask("new", view)
    ask("load", view, address=address)
    return wait(view, address)


def https(host, path="/", **query):
    return f"https://{host}:8443{path}" + ("?" + urllib.parse.urlencode(query) if query else "")


def http_(host, path="/", **query):
    return f"http://{host}:8480{path}" + ("?" + urllib.parse.urlencode(query) if query else "")


def levels(processes):
    found = {}
    for line in phone(f"{ROOT}/usr/local/bin/tslevel {ENGINE} {' '.join(map(str, processes))}").splitlines():
        number, _, rest = line.partition(" ")
        match = re.search(r"level=(\d)", rest)
        found[int(number)] = int(match[1]) if match else rest
    return found


failures = []


def check(passed, name, detail=""):
    if not passed:
        failures.append(name)
    print(f"{'ok    ' if passed else 'FAILED'}  {name}{'' if passed else '   ' + str(detail)}", flush=True)


def allowed(view, wanted, name):
    """What the page's own process may do, read from its memory, and what the page itself sees."""
    process = views()[view]["process"]
    level = levels([process]).get(process)
    page = script("return probe()", view)
    seen = (3 if page["wasm"] else min(level, 2) if isinstance(level, int) else 9) | (WEBGL if page["webgl"] else 0)
    for key, bit in ("voice", VOICE), ("video", VIDEO):
        seen |= wanted & bit if page[key] is None else bit if page[key] else 0
    check(level == wanted & 3 and seen == wanted and page["calls"] == bool(wanted & (VOICE | VIDEO)), name, f"wanted {wanted}, JIT level {level}, page sees {seen} (process {process})")
    return page


def settings(values):
    text = plistlib.dumps(values).decode()
    phone(f"cat > /var/mobile/tsumugi-test.plist; {ROOT}/usr/libexec/tsumugi-settings < /var/mobile/tsumugi-test.plist; echo $?; rm -f /var/mobile/tsumugi-test.plist", text)


def fresh():
    for name in list(views()):
        ask("close", name)
    ask("new")


FULL = {"Compiler": "Full", "WebAssembly": True}
NOTHING = {"Compiler": "Off", "WebAssembly": False, "WebGL": False, "VoiceCalls": False, "VideoCalls": False}
TRUSTED = {"WebGL": False, "VoiceCalls": False, "VideoCalls": False, "Rules": {
    "trusted.localtest.me": {**FULL, "WebGL": True, "VoiceCalls": True, "VideoCalls": True},
    "basic.localtest.me": {"Compiler": "Basic", "VoiceCalls": True},
    "lvh.me": {"Compiler": "Full", "WebGL": True, "VideoCalls": True, "Subdomains": True},
    "strict.lvh.me": NOTHING,
}}
OPEN = {**FULL, "Rules": {"strict.lvh.me": NOTHING, "basic.localtest.me": {"Compiler": "Basic", "WebAssembly": False}}}

# What TRUSTED gives two of them.
BASIC = 1 | VOICE
LIVELY = 2 | WEBGL | VIDEO

trusted, basic, other, lively, strict = "trusted.localtest.me", "basic.localtest.me", "other.localtest.me", "shop.lvh.me", "strict.lvh.me"


def group_plain():
    settings(TRUSTED)
    fresh()
    for address, wanted, name in (
        (https(trusted), ALL, "a trusted website gets everything"),
        (https(other), 0, "a website without a rule gets nothing"),
        (https(basic), BASIC, "the basic JIT and voice calls"),
        (https(lively), LIVELY, "the full JIT without WebAssembly, and video calls"),
        (https(strict), 0, "the closer rule wins"),
        (http_(trusted), 0, "a trusted website without https gets nothing"),
        (https("www." + trusted), ALL, "its www name gets everything too"),
        (https("sub." + trusted), 0, "another name below it doesn't, because the rule leaves subdomains out"),
        (https(trusted + "."), 0, "neither does the name with a dot at the end"),
        (https("sub." + strict), 0, "what a rule turns off is off below it too"),
        (http_("trusted.localtest.me.lvh.me"), 0, "a name that only starts like a trusted one gets nothing without https"),
    ):
        go(address)
        allowed("main", wanted, name)


def group_moves():
    settings(TRUSTED)
    fresh()
    go(https(trusted))

    for code, wanted, target, name in (
        ("location.href = '%s'", 0, https(other), "a script moves to a website without a rule"),
        ("location.href = '%s'", ALL, https(trusted), "and back to the trusted one"),
        ("const a = document.createElement('a'); a.href = '%s'; document.body.append(a); a.click()", 0, https(strict), "a link to a strict website"),
        ("location.replace('%s')", ALL, https(trusted), "location.replace to the trusted one"),
        ("const f = document.createElement('form'); f.method = 'post'; f.action = '%s'; f.innerHTML = '<input name=a value=b>'; document.body.append(f); f.submit()", 0, https(other, "/form"), "a sent form"),
    ):
        script(code % target)
        wait("main", target)
        allowed("main", wanted, name)

    for start, target, wanted, name in (
        (trusted, https(strict), 0, "a trusted website redirects to a strict one"),
        (strict, https(trusted), ALL, "a strict website redirects to a trusted one"),
        (trusted, http_(trusted), 0, "a trusted website redirects to its page without https"),
        (lively, https(basic), BASIC, "a redirect from one JIT level to another"),
    ):
        ask("load", address=https(start, "/redirect", to=target))
        wait("main", target)
        allowed("main", wanted, name)

    ask("load", address=https(trusted, "/", meta=https(strict)))
    wait("main", https(strict))
    allowed("main", 0, "a page that sends its visitors on by itself")


    ask("load", address=http_(trusted, "/redirect", to=https(trusted)))
    wait("main", https(trusted))
    allowed("main", ALL, "a redirect from http to https")


def group_history():
    settings(TRUSTED)
    fresh()
    for host in (other, trusted, strict, basic):
        go(https(host))
    for step, host, wanted in (("back", strict, 0), ("back", trusted, ALL), ("back", other, 0), ("forward", trusted, ALL), ("forward", strict, 0), ("forward", basic, BASIC)):
        ask(step)
        wait("main", https(host))
        allowed("main", wanted, f"{step} to {host}")
    ask("reload")
    time.sleep(0.5)
    wait("main", https(basic))
    allowed("main", BASIC, "the same page again")

    settings({"WebGL": False, "VoiceCalls": False, "VideoCalls": False})
    time.sleep(2)
    ask("back")
    ask("back")
    time.sleep(0.5)
    for _ in range(2):
        host = views()["main"]["address"].split("/")[2].split(":")[0]
        allowed("main", 0, f"after all rules are gone, {host} from the history gets nothing")
        ask("back")
        time.sleep(1.5)


def group_windows():
    settings(TRUSTED)
    fresh()
    for start, target, wanted, name in (
        (trusted, https(strict), 0, "a trusted page opens a strict one"),
        (strict, https(trusted), ALL, "a strict page opens a trusted one"),
        (trusted, https(other), 0, "a trusted page opens one of the same domain without a rule"),
    ):
        for how, tail in (("window", ""), ("window without a way back", ", '_blank', 'noopener'")):
            fresh()
            go(https(start))
            script(f"window.other = window.open('{target}'{tail}); return !!window.other")
            time.sleep(0.5)
            wait("window 1", target)
            processes = views()
            page = script("return probe()", "window 1")
            level = levels([processes["window 1"]["process"]]).get(processes["window 1"]["process"])
            check(level <= wanted & 3 and (not page["webgl"] or wanted & WEBGL) and (not page["calls"] or wanted & (VOICE | VIDEO)), f"{name}, {how} (level {level}, opener {page['opener']})", (level, page))
            allowed("main", ALL if start == trusted else 0, "    and the first window stays as it was")

    fresh()
    go(https(trusted))
    script("window.other = window.open(''); return !!window.other")
    time.sleep(1)
    shown = views()
    check(shown["window 1"]["process"] == shown["main"]["process"], "an empty window stays with its trusted page")
    script(f"window.other.location = '{https(strict)}'")
    wait("window 1", https(strict))
    allowed("window 1", 0, "and gets its own process when it goes to a strict website")

    fresh()
    go(https(trusted, "/", frame=https(strict, "/", open=https(strict, "/second"))))
    wait("window 1", https(strict, "/second"))
    allowed("window 1", 0, "a strict website in a frame of a trusted page opens a window of its own")
    allowed("main", ALL, "    and the trusted page stays as it was")

    fresh()
    go(https(strict))
    script(f"window.other = window.open('{https(strict, '/second')}'); return !!window.other")
    time.sleep(0.5)
    wait("window 1", https(strict, "/second"))
    script(f"window.opener.location = '{https(trusted)}'", "window 1")
    wait("main", https(trusted))
    level = levels([views()["main"]["process"]])
    check(True, f"a strict window sends its opener to a trusted website (level {level})")
    allowed("window 1", 0, "    and the strict window stays as it was")


def group_empty():
    settings(TRUSTED)
    fresh()
    go(https(strict))
    script("const u = URL.createObjectURL(new Blob(['<script>' + traits + draws + devices + probe + '<\\/script>blob'], { type: 'text/html' })); location.href = u")
    time.sleep(1.5)
    allowed("main", 0, "a page made from data by a strict page")

    go(https(trusted))
    script("const u = URL.createObjectURL(new Blob(['<script>' + traits + draws + devices + probe + '<\\/script>blob'], { type: 'text/html' })); location.href = u")
    time.sleep(1.5)
    allowed("main", ALL, "a page made from data by a trusted page")

    fresh()
    text = "<script src='https://trusted.localtest.me:8443/page.js'></script>made by the app"
    ask("html", text=text)
    time.sleep(1.5)
    allowed("main", 0, "a page made by the app gets the general settings")

    ask("html", text=text, address=https(trusted))
    time.sleep(1.5)
    allowed("main", 0, "also when the app says that it belongs to a trusted website")


def worker(kind):
    if kind == "service":
        return script("""const r = await navigator.serviceWorker.register('/service.js'); await navigator.serviceWorker.ready;
            for (let i = 0; i < 40 && !navigator.serviceWorker.controller; i++) await new Promise(d => setTimeout(d, 100));
            const answer = new Promise(d => navigator.serviceWorker.onmessage = e => d(e.data)); (navigator.serviceWorker.controller ?? r.active).postMessage(1);
            const value = await Promise.race([answer, new Promise(d => setTimeout(d, 8000))]); await r.unregister(); return value""")
    make = "const w = new SharedWorker('/shared.js').port; w.start?.()" if kind == "shared" else "const w = new Worker('/shared.js')"
    return script(make + "; const answer = new Promise(d => w.onmessage = e => d(e.data)); w.postMessage(1); return await Promise.race([answer, new Promise(d => setTimeout(d, 8000))])")


def group_workers():
    settings(TRUSTED)
    fresh()
    for host, wanted, name in ((trusted, False, "shared by a domain whose other pages may do nothing"), (strict, False, "of a strict website"), (lively, False, "of a domain with a strict part")):
        go(https(host))
        for kind in ("service", "shared"):
            seen = worker(kind)
            check(seen is not None and seen["wasm"] == wanted, f"a {kind} worker {name}", seen)
        allowed("main", {trusted: ALL, strict: 0, lively: LIVELY}[host], "    and the page keeps what it may do")
        seen = worker("own")
        check(seen["wasm"] == (host == trusted), "    also in its own worker", seen)

    settings(OPEN)
    fresh()
    go(https(trusted))
    seen = worker("service")
    check(seen is not None and not seen["wasm"], "a service worker of a domain where one part is only basic has no WebAssembly", seen)
    go(https(strict))
    seen = worker("service")
    check(seen is not None and not seen["wasm"], "a service worker of a strict website when everything else is allowed", seen)


def group_open():
    settings(OPEN)
    fresh()
    for address, wanted, name in (
        (https(trusted), ALL, "everything on: a website without a rule"),
        (https(strict), 0, "everything on: the strict website"),
        (http_(strict), 0, "everything on: the strict website without https"),
        (https(lively), ALL, "everything on: its domain"),
        (https(basic), STANDARD | 1, "everything on: the basic JIT"),
    ):
        go(address)
        allowed("main", wanted, name)

    go(https(trusted, "/", frame=https(strict)))
    allowed("main", ALL, "a strict website in a frame doesn't change the page around it")
    go(https(strict, "/", frame=https(trusted)))
    allowed("main", 0, "another website in a frame doesn't help a strict page")

    go(https(strict, "/", **{"opener-policy": "same-origin"}))
    allowed("main", 0, "a strict page that asks for a process of its own")
    go(https(trusted, "/", **{"opener-policy": "same-origin"}))
    allowed("main", ALL, "a page without a rule that asks for one")


def group_reload():
    settings({})
    fresh()
    go(https(trusted))
    allowed("main", STANDARD, "before: no JIT")
    ask("new", "second")
    go(https(lively), "second")
    ask("hide", "second")
    hidden = views()["second"]["process"]

    settings(FULL)
    time.sleep(3)
    wait("main", https(trusted))
    allowed("main", ALL, "the page in front gets the JIT without a touch")
    check(views()["second"]["process"] == hidden, "a hidden page waits")
    ask("show", "second")
    time.sleep(2)
    wait("second", https(lively))
    allowed("second", ALL, "and changes when it's shown")

    before = views()["main"]["process"]
    ask("hide", "second")
    settings(FULL)
    time.sleep(1.5)
    check(views()["main"]["process"] == before, "saving the same settings again changes nothing")

    settings({**FULL, "Rules": {"strict.lvh.me": NOTHING}})
    time.sleep(1.5)
    check(views()["main"]["process"] == before, "a rule for another website leaves this page alone")

    for value in ({}, FULL, {"Compiler": "Basic"}, {}, FULL, {"Compiler": "Basic"}):
        settings(value)
    time.sleep(3)
    wait("main", https(trusted))
    allowed("main", STANDARD | 1, "after six quick changes the last one counts")

    ask("load", address=https(trusted, "/form"), body="a=b")
    time.sleep(0.5)
    wait("main", https(trusted, "/form"))
    form = views()["main"]["process"]
    settings(FULL)
    time.sleep(2)
    check(views()["main"]["process"] == form, "a page that came from a form isn't sent again")
    check(not ask("views")["endings"], "no page ended by itself", ask("views")["endings"])


def group_marks():
    """A link to a place in the same page must not cost the user the page, and nothing else may use that way out."""
    settings({})
    fresh()
    ask("load", address=https(trusted, "/form"), body="a=b")
    wait("main", https(trusted, "/form"))
    script("window.kept = 1; return 1")
    settings(FULL)
    time.sleep(2)
    script("location.hash = 'part'")
    time.sleep(1)
    check(script("return window.kept ?? 0") == 1, "a link to a place in the page keeps the page after a change")

    ask("load", address=https(other, "/#part"))
    wait("main", https(other, "/#part"))
    allowed("main", ALL, "a new page with a mark in its address gets the new settings")

    settings({"Rules": {trusted: FULL}})
    time.sleep(2)
    go(https(trusted))
    allowed("main", ALL, "a trusted page")
    script(f"location.href = '{https(strict, '/#part')}'")
    wait("main", https(strict, "/#part"))
    allowed("main", STANDARD, "a link with a mark to another website still changes the process")


def group_crash():
    settings(TRUSTED)
    fresh()
    go(https(trusted))
    phone(f"kill -9 {views()['main']['process']}")
    time.sleep(1)
    ask("reload")
    time.sleep(1)
    wait("main", https(trusted))
    allowed("main", ALL, "a trusted page after a crash")

    ask("load", address=https(strict))
    wait("main", https(strict))
    phone(f"kill -9 {views()['main']['process']}")
    time.sleep(1)
    ask("reload")
    time.sleep(1)
    wait("main", https(strict))
    allowed("main", 0, "a strict page after a crash")

    ask("new", "again")
    ask("restore", "again", **{"from": "main"})
    time.sleep(1)
    if views()["again"]["address"]:
        wait("again", https(strict))
        allowed("again", 0, "a strict page that the app restores")
        ask("back", "again")
        wait("again", https(trusted))
        allowed("again", ALL, "and the trusted one before it")

    ask("load", address="https://trusted.localtest.me:9/")
    time.sleep(1.5)
    ask("load", address=https(strict))
    wait("main", https(strict))
    allowed("main", 0, "a strict page after one that didn't load")

    # WebKit then never changes the process, so the page keeps the one from the general settings.
    ask("new", "single", single=True)
    go(https(trusted), "single")
    allowed("single", 0, "an app that wants one process for everything: a trusted page")
    go(https(strict), "single")
    allowed("single", 0, "and a strict one")


def group_refuse():
    """The app is made to believe in old settings, so it picks a process that may do too much. The page side has to notice."""
    settings(FULL)
    fresh()
    go(https(trusted))
    allowed("main", ALL, "before")
    phone(f"cat > {ROOT}/usr/lib/tsumugi/Settings.plist", plistlib.dumps({}).decode())
    ask("load", address=https(trusted, "/second"))
    time.sleep(3)
    shown = views()["main"]
    check(shown["address"] != https(trusted, "/second") and not shown["loading"], "a page in a process that may do too much isn't shown", shown)
    settings({"WebGL": False})
    time.sleep(2)
    ask("load", address=https(trusted, "/second"))
    wait("main", https(trusted, "/second"))
    allowed("main", VOICE | VIDEO, "and loads once the app knows the new settings")


def parts(agent):
    device, engine, browser = re.fullmatch(r"Mozilla/5\.0 \((.*?)\) (\S+(?: \(.*?\))?) (.*)", agent).groups()
    return {"Device": device, "Engine": engine, "Browser": browser}


def group_agent():
    chrome = "Mozilla/5.0 (Linux; Android 10; K) AppleWebKit/537.36 (KHTML, like Gecko) Chrome/160.0.0.0 Mobile Safari/537.36"
    windows = "Mozilla/5.0 (Windows NT 10.0; Win64; x64) AppleWebKit/537.36 (KHTML, like Gecko) Chrome/160.0.0.0 Safari/537.36"
    firefox = "Mozilla/5.0 (Android 16; Mobile; rv:162.0) Gecko/162.0 Firefox/162.0"
    toaster = "Mozilla/5.0 (Kitchen) Toaster/2.0 Bread/9"
    settings({**parts(firefox), "Platform": "Everywhere", "Rules": {
        trusted: parts(chrome),
        basic: {**parts(toaster), "Platform": "Counter", "Vendor": "Me"},
        strict: {"Device": "", "Engine": "", "Browser": ""},
        lively: {"Vendor": "Shop"},
    }})
    fresh()
    for host, agent, *others in (
        (other, firefox, "5.0 (Android 16)", "Everywhere", ""),
        (trusted, chrome, chrome[8:], "Linux armv81", "Google Inc."),
        (basic, toaster, toaster[8:], "Counter", "Me"),
        (strict, None, None, None, "Apple Computer, Inc."),
        (lively, firefox, "5.0 (Android 16)", "Everywhere", "Shop"),
    ):
        go(https(host, "/", frame=https(lively)))
        page = script("return probe()")
        told = [page[key] for key in ("appVersion", "platform", "vendor")]
        check(page["userAgent"] == page["sent"] and (page["userAgent"] == agent if agent else "AppleWebKit/605" in page["userAgent"]), f"{host} is told its user agent, by header and script", page)
        check(all(want is None or want == have for want, have in zip(others, told)), "    and the other three texts", told)
        frame = script("const f = document.getElementById('frame'); return [f.contentWindow === null]")
        check(frame == [False], "    with a frame of another website inside")
        for kind in ("own", "shared", "service"):
            seen = worker(kind)
            check(seen and seen["sent"] == page["userAgent"], f"    also in the request of its {kind} worker", seen)
            # Without a text from the user, WebKit's own answers differ on an iPad: pages say Mac and workers say iPad.
            if agent:
                check(seen and all(seen[key] == page[key] for key in ("userAgent", "appVersion", "platform")), f"    and in the {kind} worker itself", seen)

    settings({"Platform": "Alone"})
    time.sleep(2)
    go(https(other))
    page = script("return probe()")
    standard = page["userAgent"]
    check(page["platform"] == "Alone" and "AppleWebKit/605" in standard and page["vendor"] == "Apple Computer, Inc.", "a platform alone changes nothing else", page)

    settings({"Platform": "Next"})
    time.sleep(3)
    check(script("return navigator.platform") == "Next", "an open page is told a new one without a touch", script("return navigator.platform"))

    settings({**parts(windows)})
    go(https(other))
    page = script("return probe()")
    check((page["userAgent"], page["appVersion"], page["platform"], page["vendor"]) == (windows, windows[8:], "Win32", "Google Inc."), "Chrome on Windows", page)

    # This app has no name of its own, so its user agent ends with what WebKit puts there, and on most iPads with the engine.
    tail = standard.split(") ", 1)[1]
    settings({"Device": "Kitchen"})
    ask("new", "named", name="Oven/3")
    go(https(other))
    page = script("return probe()")
    check(page["userAgent"] == page["sent"] == f"Mozilla/5.0 (Kitchen) {tail}" and "Safari" not in tail, "a device alone doesn't make an app say that it is Safari", page["userAgent"])
    go(https(trusted), "named")
    page = script("return probe()", "named")
    check(page["userAgent"] == page["sent"] and page["userAgent"].startswith("Mozilla/5.0 (Kitchen) AppleWebKit/605") and page["userAgent"].endswith(" Oven/3"), "a view with a name of its own keeps it", page["userAgent"])

    settings({"Browser": "Bread/9"})
    time.sleep(2)
    go(https(other))
    page = script("return probe()")
    check(page["userAgent"].endswith(") Bread/9") and page["userAgent"].split(") ")[0] == standard.split(") ")[0], "a browser alone leaves the device", page["userAgent"])

    settings({"Rules": {trusted: parts(chrome)}})
    ask("new", "own", agent="App/1.0")
    go(https(trusted), "own")
    page = script("return probe()", "own")
    check(page["userAgent"] == "App/1.0" and page["appVersion"] == "1.0" and page["vendor"] == "Apple Computer, Inc.", "an app that sets its own text keeps it", page)


MAKE_CALL = """
    window.call = new RTCPeerConnection();
    const sounds = new AudioContext(), tone = sounds.createOscillator(), end = sounds.createMediaStreamDestination(), canvas = document.createElement('canvas');
    tone.connect(end); tone.start(); sounds.resume();
    canvas.width = 320; canvas.height = 240;
    const context = canvas.getContext('2d'); let count = 0;
    setInterval(() => { context.fillStyle = `hsl(${count++ * 7 % 360} 80% 50%)`; context.fillRect(0, 0, 320, 240); }, 66);
    const tracks = [end.stream.getAudioTracks()[0], canvas.captureStream(15).getVideoTracks()[0]];
"""
SETTLE = "await Promise.race([new Promise(done => { call.onicegatheringstatechange = () => call.iceGatheringState === 'complete' && done(); if (call.iceGatheringState === 'complete') done(); }), new Promise(done => setTimeout(done, 4000))]); return call.localDescription.sdp"
ADD = "for (const track of tracks) call.addTrack(track, new MediaStream([track]));"
# The state of the whole call stays at "connecting" now and then when both ends are on one device, also with everything on.
RECEIVED = """const found = { packets: 0, sound: 0, frames: 0, state: call.getSenders()[0]?.transport?.state };
    for (const entry of (await call.getStats()).values()) if (entry.type === 'inbound-rtp') { if (entry.kind === 'audio') { found.packets += entry.packetsReceived; found.sound += entry.totalAudioEnergy ?? 0; } else found.frames += entry.framesDecoded ?? 0; }
    return found"""


def group_calls():
    """Two websites with different settings call each other. The one that may do less must not break the call for the other."""
    sides = {trusted: {}, basic: {"VideoCalls": False}, lively: {"VoiceCalls": False}}
    settings({"Rules": sides})
    for caller, called in ((trusted, "again." + other), (basic, trusted), (trusted, basic), (lively, trusted), (trusted, lively), (basic, lively), (lively, basic), (basic, "www." + basic), (lively, "www." + lively)):
        fresh()
        ask("new", "second")
        go(https(caller))
        go(https(called), "second")
        offer = script(f"{MAKE_CALL}{ADD} await call.setLocalDescription(); {SETTLE}")
        answer = script(f"{MAKE_CALL} await call.setRemoteDescription({{ type: 'offer', sdp: {json.dumps(offer)} }}); {ADD} await call.setLocalDescription(); {SETTLE}", "second")
        script(f"await call.setRemoteDescription({{ type: 'answer', sdp: {json.dumps(answer)} }})")
        time.sleep(5)

        plain = [sides.get(name.removeprefix("www."), {}) for name in (caller, called)]
        voice, video = (all(side.get(key, True) for side in plain) for key in ("VoiceCalls", "VideoCalls"))
        seen = [script(RECEIVED), script(RECEIVED, "second")]
        check(all(end["state"] == "connected" and (end["sound"] > 0) == voice and (end["frames"] > 0) == video for end in seen), f"{caller} calls {called}: {'sound' if voice else 'no sound'}, {'pictures' if video else 'no pictures'}", seen)

    # The app says no to every page that asks, which looks different from a device that has none.
    for host, voice, video in ((basic, True, False), (lively, False, True), (other, True, True)):
        fresh()
        go(https(host))
        errors = [script(f"return await navigator.mediaDevices.getUserMedia({{ {kind}: true }}).then(() => 'given', error => error.name)") for kind in ("audio", "video")]
        check([error != "NotFoundError" for error in errors] == [voice, video], f"{host} {'may' if voice else 'may not'} ask for the microphone and {'may' if video else 'may not'} ask for the camera", errors)
        print("       ", errors, script("return (await navigator.mediaDevices.enumerateDevices()).map(device => device.kind).join(' ')"))


def main():
    signal.signal(signal.SIGTERM, lambda *_: sys.exit("stopped"))
    groups = {name[6:]: value for name, value in globals().items() if name.startswith("group_")}
    folder = tempfile.mkdtemp()
    serve(8801 + MOVE, Control)
    serve(8480 + MOVE, Pages)
    serve(8443 + MOVE, Pages, certificate(folder))
    # An app that is still open would take the first command and then be closed with it, so the way to the Mac opens after the launch.
    print(phone(os.environ.get("LAUNCH", f"icli app relaunch {APP} >/dev/null 2>&1; echo launched")).strip())
    tunnel = subprocess.Popen(["ssh", "-N", "-o", "ControlMaster=no", "-o", "ControlPath=none", "-o", "ExitOnForwardFailure=yes", *sum((["-R", f"127.0.0.1:{p}:127.0.0.1:{p + MOVE}"] for p in (8801, 8480, 8443)), []), HOST])
    kept = phone(f"cat {ROOT}/usr/lib/tsumugi/Settings.plist 2>/dev/null")
    try:
        time.sleep(1)
        if tunnel.poll() is not None:
            sys.exit("the tunnel to the phone closed: is another run still going?")
        commands.put({"do": "views"})
        try:
            answers.get(timeout=15)
        except queue.Empty:
            sys.exit("the test app doesn't answer: is it open?")
        for name in sys.argv[2:] or groups:
            print(f"--- {name}")
            try:
                groups[name]()
            except Exception as error:
                check(False, f"{name} stopped", repr(error))
    finally:
        settings(plistlib.loads(kept.encode()) if kept else {})
        phone(f"cat > {ROOT}/usr/lib/tsumugi/Settings.plist" if kept else f"rm {ROOT}/usr/lib/tsumugi/Settings.plist", kept)
        same = phone(f"cat {ROOT}/usr/lib/tsumugi/Settings.plist 2>/dev/null") == kept
        print("settings are back as they were" if same else "SETTINGS ARE NOT BACK")
        tunnel.terminate()

    print(f"{len(failures)} failed")
    return bool(failures)


sys.exit(main())
