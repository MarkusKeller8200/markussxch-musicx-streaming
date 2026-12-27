"""Read one explicitly selected public HTTPS MP3 source. No URL from a request."""
import http.client
from http.server import BaseHTTPRequestHandler, HTTPServer
import ipaddress
import os
import socket
import ssl
import subprocess
import threading
import time
from urllib.parse import urlsplit

from adhoc import read, choices
from radio_files import decoder
from scheduled import permission


def connect(host):
    addresses = socket.getaddrinfo(host,443,type=socket.SOCK_STREAM)
    for family,kind,proto,_,addr in addresses:
        ip = ipaddress.ip_address(addr[0])
        if not ip.is_global or ip.is_multicast or ip.is_reserved or getattr(ip,"ipv4_mapped",None):
            raise ValueError("public host required")
    family,kind,proto,_,addr = addresses[0]
    with socket.socket(family,kind,proto) as sock:
        sock.settimeout(5)
        sock.connect(addr)
        context = ssl.create_default_context()
        context.minimum_version = ssl.TLSVersion.TLSv1_2
        return context.wrap_socket(sock,server_hostname=host)


class Adapter(BaseHTTPRequestHandler):
    def log_message(self,*args):
        pass

    def do_GET(self):
        if self.path.startswith("/plan/"):
            if os.getenv("MXT_SCHEDULED")!="1":
                return self.send_error(403)
            try:
                source,deadline,allowed = permission(self.path[6:])
            except (ValueError,KeyError,OSError,TypeError,OverflowError,RecursionError):
                return self.send_error(403)
        else:
            row = read()
            source = choices().get(row["source"])
            if not source or self.path!="/"+row["id"] or not 0<=time.time()-row["at"]<15:
                return self.send_error(403)
            deadline = time.monotonic()+row["minutes"]*60+240
            def allowed():
                return read()["id"]==row["id"] and row["source"] in choices()
        url = urlsplit(source["url"])
        with connect(url.hostname) as sock:
            sock.sendall(f"GET {url.path or '/'} HTTP/1.1\r\nHost: {url.hostname}\r\nConnection: close\r\n\r\n".encode("ascii"))
            with http.client.HTTPResponse(sock) as response:
                response.begin()
                if response.status!=200 or response.headers.get_content_type()!="audio/mpeg":
                    return self.send_error(502)
                self.send_response(200)
                self.end_headers()
                self.connection.settimeout(3)
                cmd = [decoder(),"-nostdin","-v","error","-protocol_whitelist","pipe",
                       "-re","-f","mp3","-i","pipe:0","-map","0:a:0","-ar","44100",
                       "-ac","2","-f","s16le","pipe:1"]
                with subprocess.Popen(cmd,stdin=subprocess.PIPE,stdout=subprocess.PIPE,
                                      stderr=subprocess.DEVNULL) as proc:
                    def upload():
                        try:
                            with proc.stdin:
                                while data:=response.read1(8192):
                                    proc.stdin.write(data)
                                    proc.stdin.flush()
                        except (OSError,ValueError,http.client.HTTPException):
                            pass
                    thread = threading.Thread(target=upload,daemon=True)
                    thread.start()
                    def guard():
                        try:
                            while (proc.poll() is None and time.monotonic()<deadline
                                   and allowed()):
                                time.sleep(.5)
                        finally:
                            proc.kill()
                    threading.Thread(target=guard,daemon=True).start()
                    try:
                        while data:=proc.stdout.read(17640):
                            self.wfile.write(data)
                    finally:
                        proc.kill()
                        try:
                            sock.shutdown(socket.SHUT_RDWR)
                        except OSError:
                            pass
                        thread.join(2)


if __name__=="__main__":
    HTTPServer(("0.0.0.0",8094),Adapter).serve_forever()
