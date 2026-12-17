"""Configurable JSON POST probe. Explicit endpoint, payload and optional environment token."""
import argparse
import json
import os
import threading
import time
from http.server import BaseHTTPRequestHandler, HTTPServer
from pathlib import Path
from urllib.error import HTTPError, URLError
from urllib.request import Request, urlopen

def probe(url, payload, token=None, timeout=15):
    headers={"Content-Type":"application/json"}
    if token:
        headers["Authorization"]="Bearer "+token
    request=Request(url,data=json.dumps(payload).encode(),headers=headers,method="POST")
    started=time.perf_counter()
    result={"status":None,"ok":False,"body":None,"error":None}
    try:
        with urlopen(request,timeout=timeout) as response:
            result["status"]=response.status
            try:
                result["body"]=json.loads(response.read())
                result["ok"]=True
            except (ValueError,UnicodeError):
                result["error"]="invalid JSON response"
    except HTTPError as exc:
        result.update(status=exc.code,error="HTTP "+str(exc.code))
    except (URLError,TimeoutError) as exc:
        result["error"]=str(exc)
    result["latency_ms"]=round((time.perf_counter()-started)*1000,2)
    return result

def self_test():
    class Handler(BaseHTTPRequestHandler):
        def log_message(self,*args):
            pass
        def do_POST(self):
            body=json.loads(self.rfile.read(int(self.headers["Content-Length"])))
            code=200 if body.get("model")=="sample" else 400
            self.send_response(code)
            self.send_header("Content-Type","application/json")
            self.end_headers()
            self.wfile.write(b'{"data":[{"url":"https://example.invalid/image.png"}]}' if code==200 else b'{"error":"invalid model"}')
    server=HTTPServer(("127.0.0.1",0),Handler)
    worker=threading.Thread(target=server.serve_forever,daemon=True)
    worker.start()
    try:
        url=f"http://127.0.0.1:{server.server_port}/images/generations"
        cases=[probe(url,{"model":"sample","prompt":"catalog image"}),probe(url,{"model":"unknown","prompt":"catalog image"})]
        assert cases[0]["ok"] and cases[0]["status"]==200
        assert not cases[1]["ok"] and cases[1]["status"]==400
        return cases
    finally:
        server.shutdown()
        server.server_close()
        worker.join()

if __name__=="__main__":
    parser=argparse.ArgumentParser()
    parser.add_argument("--url")
    parser.add_argument("--payload",type=Path)
    parser.add_argument("--output",type=Path,default=Path(__file__).resolve().parent/"api_probe_result.json")
    args=parser.parse_args()
    if bool(args.url)!=bool(args.payload):
        parser.error("url and payload must be supplied together")
    result=probe(args.url,json.loads(args.payload.read_text(encoding="utf-8")),os.getenv("AI_PROBE_TOKEN")) if args.url else self_test()
    args.output.write_text(json.dumps(result,ensure_ascii=False,indent=2),encoding="utf-8")
    print(result)
