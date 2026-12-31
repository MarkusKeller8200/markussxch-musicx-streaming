"""Disposable HTTPS acceptance test using the existing standalone CI project."""
from http.client import HTTPSConnection
import json
from pathlib import Path
import re
import secrets
import ssl
import subprocess
import tempfile
import time
from urllib.parse import urlencode


def check(compose, env_file):
    with tempfile.TemporaryDirectory() as temp:
        root = Path(temp)
        context = ssl.SSLContext(ssl.PROTOCOL_TLS_CLIENT)
        for name, host in (("portal","DNS:localhost"),("player","IP:127.0.0.1")):
            folder = root/name
            folder.mkdir()
            subprocess.run(["openssl","req","-x509","-newkey","rsa:2048","-nodes","-days","1",
                            "-subj","/CN="+name,"-addext","subjectAltName="+host,
                            "-keyout",str(folder/"key.pem"),"-out",str(folder/"cert.pem")],
                           check=True,stderr=subprocess.DEVNULL)
            # Temporary CI material under a private directory, readable by the container UID.
            (folder/"key.pem").chmod(0o444)
            context.load_verify_locations(str(folder/"cert.pem"))
        (root/"accounts").mkdir()
        import base64
        from portal_accounts import totp
        otp_key = secrets.token_bytes(20)
        operator = "operator@radio.example"
        (root/"accounts/admin-codes.json").write_text(json.dumps({operator:base64.b32encode(otp_key).decode()}))
        # Keep the disposable admin handoff inside the private test container.
        overlay = root/"test-release.yaml"
        overlay.write_text("services:\n  web:\n    environment:\n      MXT_RELAY_OUT: /data\n")
        with env_file.open("a") as out:
            print("MXT_TLS_DIR="+str(root),file=out)

        def secure(*args,**kwargs):
            return compose("-f","compose.portal.yaml",*args,**kwargs)
        from live_profiles import enrol
        directory = root/"dj"
        secret = enrol(directory,"tester@radio.example","test")
        # Isolated, disposable profile. No sender credentials in the portal.
        (directory/"portal").chmod(0o755)
        (directory/"portal/profiles.json").chmod(0o444)
        with env_file.open("a") as out:
            print("MXT_DJ_DIR="+str(directory),file=out)
        relay = root/"relay"
        relay.mkdir()
        sources = [dict(name="Test",url="https://news.radio.example/live",until="2040-12-31")]
        (relay/"approved.json").write_text(json.dumps(sources))
        with env_file.open("a") as out:
            print("MXT_RELAY_DIR="+str(relay),file=out)
        def studio(*args,**kwargs):
            return secure("-f","compose.live.yaml","-f","compose.relay-plan.yaml","-f",str(overlay),*args,**kwargs)
        cfg = json.loads(studio("config","--format","json",capture=True))["services"]
        assert not cfg["sender"].get("ports") and set(cfg["sender"]["networks"])=={"radio"}
        ports = cfg["dj-bridge"]["ports"]
        assert len(ports)==1 and ports[0]["host_ip"]=="127.0.0.1" and ports[0]["target"]==8091
        services=json.loads(secure("config","--format","json",capture=True))["services"]
        for name,service in services.items():
            ports=service.get("ports",[])
            expected={"web":18083,"player":18084}.get(name)
            assert [(p["host_ip"],int(p["published"])) for p in ports]==([("127.0.0.1",expected)] if expected else [])
        admin_password = secrets.token_urlsafe(24)
        create_admin = ("import json,sys,portal,setup_station;from pathlib import Path;"
                        "setup_station.first_admin(portal.DB,Path('/access/admin-codes.json'),"
                        "*json.load(sys.stdin))")
        step = int(time.time())//30
        secure("run","--rm","--no-deps","-T","web","python3","-c",create_admin,
               data=json.dumps([operator,admin_password,totp(otp_key,step)]).encode())
        password=secrets.token_urlsafe(24)
        provision="import sys,portal;portal.Accounts(portal.DB).set_password('tester@radio.example','user',sys.stdin.read())"
        secure("run","--rm","--no-deps","-T","web","python3","-c",provision,data=password.encode())
        sender=compose("ps","-q","sender",capture=True)
        studio("up","-d","--no-build","--no-deps","--force-recreate","web","player")

        def get(path,port=18083,body=None,cookie="",extra=None):
            host="localhost" if port==18083 else "127.0.0.1"
            headers={"Cookie":cookie,"Origin":f"https://{host}:{port}",
                     "Content-Type":"application/x-www-form-urlencoded"}
            headers.update(extra or {})
            client=HTTPSConnection(host,port,context=context,timeout=10)
            client.request("GET" if body is None else "POST",path,body,headers)
            return client.getresponse()

        for _ in range(30):
            try:
                with get("/embed",18084) as public, get("/login") as login:
                    assert public.status==login.status==200
                    break
            except OSError:
                time.sleep(1)
        else:
            raise RuntimeError("HTTPS startup failed")
        for path in ("/api/library","/api/status","/admin/","/accounts","/live","/api/relay-sources"):
            assert get(path).status==401
            assert get(path,18084).status in (403,404)
        for path in ("/api/queue", "/api/workspace", "/api/services/player/restart", "/relay", "/adhoc"):
            with get(path, body="") as anonymous:
                assert anonymous.status == 401, path
            with get(path, 18084, body="") as listener:
                assert listener.status in (403, 404, 405, 501), path
        for path in ("/", "/embed"):
            with get(path, 18084) as public:
                assert public.status == 200 and b'href="/info"' in public.read()
        with get("/info", 18084) as public:
            content = public.read()
            assert public.status == 200 and b"Angabe offen" in content
            assert all(token not in content for token in (b"<script", b"/api/", b"Start-MusiCX", b"src="))
        with get("/musicx.mp3",18084) as audio:
            assert audio.status==200 and audio.read(4096)
            with get("/login",body=urlencode(dict(email="tester@radio.example",password=password))) as r:
                assert r.status==303
                cookie=r.getheader("Set-Cookie")
                assert cookie.startswith("__Host-mxt=") and "Secure;" in cookie
                cookie=cookie.split(";")[0]
            page=get("/",cookie=cookie).read()
            assert b'id="dayRelay"' in page and b'id="weekRelay"' in page
            assert json.load(get("/api/relay-sources",cookie=cookie))==sources
            assert get("/relay",cookie=cookie).status==403
            print("Private relay sources and planner controls OK")
            assert b"portal-user" in page and page.count(b'href="/live"')>=2
            profile = get("/live",cookie=cookie).read()
            assert b"/test.mp3" in profile and b"18091" in profile and secret.encode() not in profile
            assert get("/live-copy.js",cookie=cookie).status==200
            secret = enrol(directory,"tester@radio.example","studio")
            directory.chmod(0o755)
            (directory/"sender.json").chmod(0o444)
            (directory/"portal/profiles.json").chmod(0o444)
            changed = get("/live",cookie=cookie).read()
            assert b"/studio.mp3" in changed and b"/test.mp3" not in changed and secret.encode() not in changed
            assert b'id="dj-start"' in changed
            with get("/musicx.mp3",cookie=cookie) as monitor:
                assert monitor.status==200 and monitor.read(4096)
            print("Private DJ profile refresh and monitor OK")
            assert all(token in page for token in (b"helpDialog", b"Start-MusiCX.cmd", b"radio config -q",
                                                   b"Stop-MusiCX.cmd", b"helpPreview"))
            print("HTTPS public info and installed portal guide OK")
            marker=re.search(rb'data-session="([0-9a-f]+)"',page)[1].decode()
            for path in ("/api/library","/api/imports","/api/status","/ui.js","/portal.js"):
                assert get(path,cookie=cookie).status==200,path
            headers={"Content-Type":"application/json","X-MusiCX-Session":marker}
            data=json.dumps(dict(key="musicx.test",value="Testplan",revision=0))
            assert get("/api/workspace",body=data,cookie=cookie,extra=headers).status==200
            assert b"Testplan" in get("/",cookie=cookie).read()
            event = dict(id="trial",name="News",mode="relay",source=sources[0]["name"],
                         url=sources[0]["url"],until=sources[0]["until"],date="2027-01-04",
                         days=[0],start=720,end=721,setName="",songs=[],
                         intro=dict(id="a"*24,title="Intro",ms=3000),
                         outro=dict(id="b"*24,title="Outro",ms=3000))
            data=json.dumps(dict(key="musicx.week.v1",value=json.dumps([event]),revision=1))
            assert get("/api/workspace",body=data,cookie=cookie,extra=headers).status==200
            saved = get("/",cookie=cookie).read()
            snapshot = json.loads(re.search(rb'id="portalData"[^>]*>(.*?)</script>',saved)[1])
            assert snapshot["revision"]==2
            assert get("/api/services/player/restart",body="",cookie=cookie).status==403
            assert get("/logout",body="",cookie=cookie).status==303
            assert get("/api/session",cookie=cookie).status==401
            assert audio.read(4096)
            secure("stop","-t","2","web")
            assert audio.read(4096)
            with get("/musicx.mp3",18084) as fresh:
                assert fresh.status==200 and fresh.read(8192)
            assert sender and sender==compose("ps","-q","sender",capture=True)
        print("HTTPS portal, session, storage, logout and independent player OK")
        import ci_live
        before = int(compose("exec","-T","sender","python3","-c",
            "import json; print(json.load(open('/data/status.json'))['started_ms'])",capture=True))
        studio("up","-d","--build","--no-deps","--force-recreate","sender","dj-bridge")
        def publish_trial():
            from datetime import datetime
            from zoneinfo import ZoneInfo
            from relay_plan import window
            studio("up","-d","--no-build","--no-deps","web")
            for _ in range(30):
                try:
                    with get("/login") as check:
                        if check.status==200:
                            break
                except OSError:
                    pass
                time.sleep(1)
            else:
                raise RuntimeError("portal unavailable")
            # Setup consumed the previous code. Login requires a fresh one.
            time.sleep(max(0, (step+1)*30 + .2 - time.time()))
            form = dict(email=operator,password=admin_password,code=totp(otp_key,int(time.time())//30))
            with get("/login",body=urlencode(form)) as login:
                assert login.status==303
                ticket = login.getheader("Set-Cookie").split(";")[0]
            page = get("/",cookie=ticket).read()
            marker = re.search(rb'data-session="([0-9a-f]+)"',page)[1].decode()
            zone = ZoneInfo("Europe/Zurich")
            target = (int(time.time()+28)//60+1)*60
            # Skip non-representable minute pairs around DST transitions.
            for _ in range(130):
                local = datetime.fromtimestamp(target,zone)
                minute = local.hour*60+local.minute
                event.update(date=str(local.date()),days=[local.weekday()],start=minute,end=(minute+1)%1440)
                try:
                    if window(event,local.date(),zone)[1:3]==(target,target+60):
                        break
                except ValueError:
                    pass
                target += 60
            else:
                raise RuntimeError("no valid Zurich time")
            change = json.dumps(dict(key="musicx.week.v1",value=json.dumps([event]),revision=0))
            headers = {"Content-Type":"application/json","X-MusiCX-Session":marker}
            assert get("/api/workspace",body=change,cookie=ticket,extra=headers).status==200
            page = get("/",cookie=ticket).read()
            latest = json.loads(re.search(rb'id="portalData"[^>]*>(.*?)</script>',page)[1])
            assert latest["revision"]==1
            preview = get("/relay",cookie=ticket).read()
            assert b'value="release"' in preview
            action = dict(session=marker,revision=1,version="none",action="release")
            assert get("/relay",body=urlencode(action),cookie=ticket).status==303
            assert get("/relay",body=urlencode(action),cookie=ticket).status==409
            def exported(name):
                return studio("exec","-T","web","cat","/data/"+name,capture=True)
            data = exported("schedule.json")
            entry, = json.loads(data)
            assert entry["id"]==event["id"]
            for field in ("intro","outro"):
                ident = entry[field]["id"]
                assert re.fullmatch("[a-f0-9]{24}",ident)
                (relay/(ident+".wav")).write_bytes(exported("clips/"+ident+".wav"))
            (relay/"schedule.json").write_bytes(data)
            print("Admin release and stale form rejection OK",flush=True)
            assert get("/logout",body="",cookie=ticket).status==303
            return target

        ci_live.trial(studio,get,secret,before,root/"player",context,snapshot,publish_trial)

        # Independent control directory, never mount account data in the sender.
        import ci_session
        ci_session.trial(secure,get,env_file,root,secret,operator,admin_password,otp_key)

        # Only the disposable portal changes. Nothing is published externally.
        with env_file.open("a") as out:
            print("MXT_DJ_HOST=dj.radio.example",file=out)
            print("MXT_DJ_PUBLIC_PORT=23119",file=out)
        enrol(directory,"tester@radio.example","remote")
        (directory/"portal/profiles.json").chmod(0o444)
        studio("up","-d","--no-build","--no-deps","--force-recreate","web")
        for _ in range(30):
            try:
                with get("/login") as login:
                    if login.status==200:
                        break
            except OSError:
                pass
            time.sleep(1)
        else:
            raise RuntimeError("Portal restart failed")
        with get("/login",body=urlencode(dict(email="tester@radio.example",password=password))) as login:
            assert login.status==303
            session = login.getheader("Set-Cookie").split(";")[0]
        remote = get("/live",cookie=session).read()
        for value in (b'dj.radio.example',b'23119',b'/remote.mp3'):
            assert remote.count(b'value="'+value+b'"')==2
        assert b"/studio.mp3" not in remote and b"18091" not in remote
        assert get("/logout",body="",cookie=session).status==303
        print("Alternate HTTPS DJ profile, host and port OK (isolated test)")
