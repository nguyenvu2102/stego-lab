"""Local demo. Run python dashboard.py --export or python dashboard.py."""
import base64, csv, io, json, os, subprocess, sys, tempfile, webbrowser
from http.server import BaseHTTPRequestHandler, HTTPServer
from pathlib import Path
from time import perf_counter
from statistics import median
import numpy as np
from PIL import Image, ImageOps

ROOT = Path(__file__).resolve().parent
SRC = ROOT/'images to demo'
CLI = Path(os.getenv('F5_CLI', Path(tempfile.gettempdir())/'hust-dfir-f5stegojs-012/node_modules/f5stegojs/bin/f5stego'))
PAGES = {
    '/': ('demo.html', 'text/html'),
    '/benchmark': ('dashboard.html', 'text/html'),
    '/lab.css': ('lab.css', 'text/css'),
}
METHODS = ['DCT-QIM','DWT-QIM','DFT-QIM']
try:
    from benchmark import transform_channel as original
except ModuleNotFoundError:
    original = None

def transform(a, method, n, bits=None, trace=False):
    if original and not trace:
        return original(a, method, n, bits)
    # Equivalent orthonormal transforms for installations with only NumPy.
    h,w = a.shape
    a = a.astype(float)
    rng = np.random.default_rng(4901)
    def choose(size):
        return rng.choice(size,n,replace=False)
    if method == 'DCT-QIM':
        k = np.arange(8)
        d = np.cos(np.pi/8 * k[:,None] * (k+.5))/2
        d[0] /= np.sqrt(2)
        blocks = a.reshape(h//8,8,w//8,8).swapaxes(1,2)
        if original:
            from scipy.fft import dctn
            c = dctn(blocks,axes=(-2,-1),norm='ortho')
        else:
            c = d @ blocks @ d.T
        block,band = divmod(choose(h*w//16),4)
        loc = (*divmod(block,w//8), np.array([1,2,1,2])[band], np.array([2,1,3,2])[band])
    elif method == 'DWT-QIM':
        # Preserve PyWavelets' axis order, including rounding at half pixels.
        k = np.sqrt(.5)
        def split(arr):
            left,right = arr[::2]*k,arr[1::2]*k
            return left+right,left-right
        def merge(low,high):
            return np.stack((low*k+high*k,low*k-high*k),axis=1).reshape(-1,low.shape[1])
        low,high = split(a)
        ll,lh = split(low.T)
        hl,hh = split(high.T)
        c = hh.T
        if original:
            import pywt
            c = pywt.dwt2(a,'haar')[1][2]
        loc = np.unravel_index(choose(c.size),c.shape)
    else:
        c = np.fft.fft2(a,norm='ortho')
        y = np.fft.fftfreq(h)[:,None]
        r = np.hypot(y,np.fft.fftfreq(w))
        u,v = np.where((y>0)&(r>=.12)&(r<=.38))
        ix = choose(len(u))
        loc = u[ix],v[ix]
    x = c[loc].real
    if trace:
        return x,np.column_stack(loc)
    if bits is None:
        return (np.rint(x/8).astype(int)%2).astype('uint8')
    z = 8*(2*np.rint((x/8-bits)/2)+bits)
    if method == 'DCT-QIM':
        c[loc] = z
        result = (d.T @ c @ d).swapaxes(1,2).reshape(h,w)
    elif method == 'DWT-QIM':
        c[loc] = z
        result = merge(merge(ll,lh).T,merge(hl,c.T).T)
    else:
        c[loc] = z+1j*c[loc].imag
        c[-loc[0],-loc[1]] = c[loc].conj()
        result = np.fft.ifft2(c,norm='ortho').real
    return np.rint(result).clip(0,255).astype('uint8')

def encode(a,q=None):
    buf = io.BytesIO()
    Image.fromarray(a).save(buf,'JPEG' if q else 'PNG',quality=q or 95)
    return buf.getvalue()

def gray(data):
    return np.asarray(Image.open(io.BytesIO(data)).convert('L'))

def metrics(a,b):
    a,b = a.astype(float),b.astype(float)
    mse = np.mean((a-b)**2)
    def avg(x):
        t = np.pad(x,((1,0),(1,0))).cumsum(0).cumsum(1)
        return (t[7:,7:]-t[:-7,7:]-t[7:,:-7]+t[:-7,:-7])/49
    x,y = avg(a),avg(b)
    va,vb,cov = [(avg(z)-u)*49/48 for z,u in [(a*a,x*x),(b*b,y*y),(a*b,x*y)]]
    ssim = ((2*x*y+2.55**2)*(2*cov+7.65**2)/((x*x+y*y+2.55**2)*(va+vb+7.65**2))).mean()
    return dict(mse=round(float(mse),5),psnr=round(float(10*np.log10(255**2/mse)),3) if mse else '∞',ssim=round(float(ssim),6))

def timed(fn):
    times = []
    for _ in range(5):
        t = perf_counter()
        value = fn()
        times.append(1000*(perf_counter()-t))
    return value,round(median(times),3)

def f5(op,source,payload=None):
    with tempfile.TemporaryDirectory() as tmp:
        p = Path(tmp)
        (p/'in.jpg').write_bytes(source)
        args = ['node',str(CLI),op,'-p','local-dfir-pilot','in.jpg']
        if payload is not None:
            (p/'msg.bin').write_bytes(payload)
            args.append('msg.bin')
        dest = 'out.jpg' if payload is not None else 'out.bin'
        run = subprocess.run(args+[dest],cwd=p,capture_output=True,timeout=20)
        if run.returncode or not (p/dest).exists():
            raise ValueError('F5 không xử lý được ảnh. Kiểm tra dung lượng và thư viện.')
        return (p/dest).read_bytes()

def explain(opts,a,levels,bits,images,save):
    stage = int(opts['stage'])
    method = opts.get('method','DCT-QIM')
    if method not in METHODS or stage not in range(1,7):
        raise ValueError('Bước hoặc thuật toán không hợp lệ.')
    n = bits.size
    result = dict(images=images,width=a.shape[1],height=a.shape[0])
    if stage == 1:
        return result
    result.update(levels=levels.ravel().tolist(),bits=bits.tolist())
    save('levels',levels)
    if stage == 2:
        return result
    x,loc = transform(a,method,n,trace=True)
    target = 8*(2*np.rint((x/8-bits)/2)+bits)
    stego = transform(a,method,n,bits)
    save('stego',stego)
    delta = np.abs(a.astype(int)-stego)
    save('diff',np.minimum(delta*32,255).astype('uint8'))
    result.update(before=x.tolist(),target=target.tolist(),loc=loc.tolist(),
                  changed=int(np.count_nonzero(delta)),peak=int(delta.max()),**metrics(a,stego))
    def extract(name,pixels):
        values,_ = transform(pixels,method,n,trace=True)
        out = transform(pixels,method,n)
        indices = np.rint(values/8).astype(int)
        if not np.array_equal(indices%2,out):
            raise ValueError('Hệ số minh họa khác kết quả bộ đọc.')
        result[name] = dict(values=values.tolist(),indices=indices.tolist(),
                            bits=out.tolist(),errors=int(np.count_nonzero(out!=bits)))
        save(name,out.reshape(levels.shape)*255)
        mask = np.zeros((*levels.shape,3),dtype=np.uint8)
        mask[:] = [21,42,61]
        mask[(bits!=out).reshape(levels.shape)] = [255,85,65]
        save(name+'Map',mask)
    if stage >= 4:
        extract('clean',gray(encode(stego)))
    if stage >= 5:
        stream = encode(stego,int(opts['quality']))
        received = gray(stream)
        save('jpeg',stream)
        change = np.abs(stego.astype(int)-received)
        save('jdiff',np.minimum(change*8,255).astype('uint8'))
        result.update(jchanged=int(np.count_nonzero(change)),jpegBytes=len(stream))
        if stage == 6:
            extract('after',received)
    return result

def run(opts,folder=None):
    images,rows,notes = {},[],[]
    def save(name,data):
        if isinstance(data,np.ndarray):
            data = encode(data)
        ext = 'jpg' if data[:2]==b'\xff\xd8' else 'png'
        images[name] = 'data:image/'+('jpeg' if ext=='jpg' else ext)+';base64,'+base64.b64encode(data).decode()
        if folder:
            (folder/(name+'.'+ext)).write_bytes(data)
    def load(key,name):
        raw = opts.get(key)
        im = Image.open(io.BytesIO(base64.b64decode(raw.split(',')[1],validate=True)) if raw else SRC/name)
        if im.width*im.height>24000000:
            raise ValueError('Chọn ảnh dưới 24 megapixel.')
        return ImageOps.exif_transpose(im).convert('RGB')
    photo = load('photo','original_images.webp')
    logo = load('logo','logo_hust(secret).webp')
    save('photo',np.asarray(photo))
    save('logo',np.asarray(logo))
    side = int(opts.get('side',64))
    quality = int(opts.get('quality',75))
    if side not in [32,48,64] or not 1<=quality<=100:
        raise ValueError('Thông số không hợp lệ.')
    w,h = [max(128,8*round(64*v/max(photo.size))) for v in photo.size]
    a = np.asarray(ImageOps.pad(photo.convert('L'),(w,h),Image.Resampling.LANCZOS,color=255))
    levels = np.asarray(ImageOps.pad(logo.convert('L'),(side,side),Image.Resampling.LANCZOS,color=255))
    bits = (levels>=128).astype('uint8').ravel()
    save('secret',bits.reshape(side,side)*255)
    save('cover',a)
    if 'stage' in opts:
        return explain(opts,a,levels,bits,images,save)
    if not CLI.is_file():
        notes.append('F5 cần f5stegojs. Chạy setup-f5.cmd để bật rồi khởi động lại.')
    for method in METHODS+(['F5'] if CLI.is_file() else []):
        use_f5 = method=='F5'
        if use_f5:
            src = encode(a,95)
            save('cover95',src)
            cover = gray(src)
            try:
                data,ms = timed(lambda:f5('-e',src,np.packbits(bits).tobytes()))
            except (ValueError,OSError,subprocess.TimeoutExpired) as e:
                notes.append(str(e))
                continue
            stego = gray(data)
        else:
            cover = a
            stego,ms = timed(lambda:transform(a,method,bits.size,bits))
            data = encode(stego)
        save(method,data)
        save(method+'-diff',np.minimum(np.abs(stego.astype(int)-cover)*32,255).astype('uint8'))
        clean = metrics(cover,stego)
        for q in dict.fromkeys([0,90,quality,75,50]):
            key = method+'-'+str(q)
            stream = encode(stego,q) if q else data
            received = gray(stream)
            if q:
                save(key,stream)
            try:
                if use_f5:
                    raw,elapsed = timed(lambda:f5('-x',stream))
                    out = np.unpackbits(np.frombuffer(raw,np.uint8))
                else:
                    out,elapsed = timed(lambda:transform(received,method,bits.size))
            except (OSError,ValueError,subprocess.TimeoutExpired):
                out,elapsed = np.array([]),None
            errors = None
            if out.size==bits.size:
                errors = int(np.count_nonzero(out!=bits))
                save(key+'-logo',out.reshape(side,side)*255)
            rows.append(dict(method=method,q=q,bits=int(bits.size),bpp=round(bits.size/a.size,6),**clean,
                received_psnr=metrics(cover,received)['psnr'],embed_ms=ms,extract_ms=elapsed,
                errors=errors,ber_pct=None if errors is None else round(100*errors/bits.size,4),exact=errors==0))
    return dict(images=images,rows=rows,notes=notes,size=f'{w} × {h}',engine='benchmark.py' if original else 'NumPy',quality=quality)

class Handler(BaseHTTPRequestHandler):
    def reply(self,body,mime,status=200):
        self.send_response(status)
        self.send_header('Content-Type',mime+'; charset=utf-8')
        self.send_header('Content-Length',str(len(body)))
        self.end_headers()
        self.wfile.write(body)
    def do_GET(self):
        if self.path not in PAGES:
            return self.send_error(404)
        filename, mime = PAGES[self.path]
        self.reply((ROOT/filename).read_bytes(), mime)
    def do_POST(self):
        n = int(self.headers.get('Content-Length',0))
        if self.path!='/run' or n>24000000 or self.headers.get('Content-Type')!='application/json' or self.headers.get('Origin')!='http://127.0.0.1:'+str(self.server.server_port):
            return self.send_error(403)
        try:
            result = run(json.loads(self.rfile.read(n)))
            self.reply(json.dumps(result).encode(),'application/json')
        except Exception as e:
            self.reply(str(e).encode(),'text/plain',400)

if __name__=='__main__':
    if '--export' in sys.argv:
        folder = ROOT/'demo-results'
        folder.mkdir(exist_ok=True)
        result = run({},folder)
        with (folder/'benchmark.csv').open('w',newline='') as f:
            writer = csv.DictWriter(f,fieldnames=result['rows'][0])
            writer.writeheader()
            writer.writerows(result['rows'])
        print(result['engine'],result['size'])
    else:
        with HTTPServer(('127.0.0.1',0),Handler) as http:
            url = f'http://127.0.0.1:{http.server_port}/'
            print(url,flush=True)
            if '--test' not in sys.argv:
                webbrowser.open(url)
            http.serve_forever()
