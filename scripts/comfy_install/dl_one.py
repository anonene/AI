import sys
sys.path.insert(0, r"F:\AI")
from pdl_generic import download

if __name__ == "__main__":
    url, dest = sys.argv[1], sys.argv[2]
    threads = int(sys.argv[3]) if len(sys.argv) > 3 else 12
    ok = download(url, dest, threads)
    print("RESULT", ok, flush=True)
