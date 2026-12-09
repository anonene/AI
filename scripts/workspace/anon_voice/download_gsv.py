import os, sys, time
import requests

URL = "https://hf-mirror.com/lj1995/GPT-SoVITS-windows-package/resolve/main/GPT-SoVITS-v2-240821.7z"
DEST = r"F:\AI\GPT-SoVITS-v2-240821.7z"
LOG = r"F:\AI\gsv_download.log"
TOTAL_EXPECTED = 5744891255

def log(msg):
    with open(LOG, "a", encoding="utf-8") as f:
        f.write(time.strftime("%H:%M:%S ") + msg + "\n")

def attempt():
    pos = os.path.getsize(DEST) if os.path.exists(DEST) else 0
    if pos >= TOTAL_EXPECTED:
        return True
    headers = {"Range": "bytes=%d-" % pos} if pos else {}
    with requests.get(URL, headers=headers, stream=True, timeout=(10, 30)) as r:
        if pos and r.status_code == 200:
            pos = 0
        r.raise_for_status()
        total = pos + int(r.headers.get("Content-Length", 0))
        log("resume at %.2f GB total %.2f GB" % (pos / 1e9, total / 1e9))
        mode = "ab" if pos else "wb"
        done = pos
        last = time.time(); last_done = done
        with open(DEST, mode) as f:
            for chunk in r.iter_content(chunk_size=1024 * 1024):
                if chunk:
                    f.write(chunk); done += len(chunk)
                    now = time.time()
                    if now - last >= 15:
                        spd = (done - last_done) / (now - last) / 1e6
                        log("%.2f/%.2f GB %.1f MB/s" % (done / 1e9, total / 1e9, spd))
                        last, last_done = now, done
    return os.path.getsize(DEST) >= TOTAL_EXPECTED

def main():
    tries = 0
    while True:
        try:
            if attempt():
                log("DONE %d bytes" % os.path.getsize(DEST))
                return
        except Exception as e:
            tries += 1
            log("RETRY %d after error %r" % (tries, e))
            if tries > 200:
                log("GIVEUP")
                sys.exit(1)
        time.sleep(5)

if __name__ == "__main__":
    main()
