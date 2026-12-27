"""Serve a dedicated public directory on loopback with development-only reload."""
import http.server as http,sys,hashlib
from pathlib import Path
public=Path(sys.argv[1]).resolve(strict=True)
pointer=Path(__file__).with_name('pointer.js').read_bytes()
assert public.is_dir() and public!=Path.cwd()
class Handler(http.SimpleHTTPRequestHandler):
    def __init__(self,*args): super().__init__(*args,directory=str(public))
    def list_directory(self,path): self.send_error(403)
    def do_GET(self):
        p=Path(self.translate_path(self.path))
        if p.is_dir(): p=p/'index.html'
        if not p.resolve().is_relative_to(public) or any(x.startswith('.') for x in p.relative_to(public).parts):
            return self.send_error(403)
        if self.path=='/__ax_rev':
            data=hashlib.sha256(str(sorted((str(f),f.stat().st_mtime_ns) for f in public.rglob('*') if f.is_file() and not f.is_symlink())).encode()).hexdigest().encode()
            mime='text/plain'
        elif p.suffix=='.html' and p.is_file():
            data=p.read_bytes()+b'<script>'+pointer+b"""
let rev;setInterval(async()=>{try{const v=await(await fetch('/__ax_rev')).text();if(rev&&rev!==v)location.reload();rev=v}catch{}},800)
</script>"""
            mime='text/html; charset=utf-8'
        else: return super().do_GET()
        self.send_response(200);self.send_header('Content-Type',mime)
        self.send_header('Cache-Control','no-store');self.send_header('Content-Length',str(len(data)))
        self.end_headers();self.wfile.write(data)
    def do_HEAD(self): self.send_error(405)
http.ThreadingHTTPServer(('127.0.0.1',int(sys.argv[2]) if len(sys.argv)>2 else 8765),Handler).serve_forever()
