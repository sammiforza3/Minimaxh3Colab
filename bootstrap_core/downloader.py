from dataclasses import dataclass
from pathlib import Path
from concurrent.futures import ThreadPoolExecutor
import hashlib, shutil, time
from .errors import AuthenticationError, DownloadError, LargeDownloadBlocked, NotFoundError

@dataclass(frozen=True)
class DownloadPolicy:
    test_mode: bool=True; allow_large_downloads: bool=False; max_test_mb: int=20

def safe_destination(root: Path, relative_dir: str, filename: str):
    root=Path(root).resolve(); rel=Path(relative_dir)
    if rel.is_absolute() or ".." in rel.parts or Path(filename).name != filename: raise ValueError("Unsafe destination path")
    target=(root/rel/filename).resolve()
    if root != target and root not in target.parents: raise ValueError("Destination escapes runtime root")
    return target

def file_sha256(path):
    h=hashlib.sha256()
    with Path(path).open("rb") as f:
        for chunk in iter(lambda:f.read(8*1024*1024),b""): h.update(chunk)
    return h.hexdigest()

class ModelDownloader:
    def __init__(self,runtime_root: Path,cache_root: Path,policy: DownloadPolicy,token=None,progress=None):
        self.runtime_root=Path(runtime_root); self.cache_root=Path(cache_root); self.policy=policy; self.token=token; self.progress=progress or (lambda message:None); self.large_model_bytes_downloaded=0
    def _emit(self,message): self.progress(message)
    def metadata(self,repo,repo_path):
        from huggingface_hub import get_hf_file_metadata,hf_hub_url
        self._emit(f"[HF] Reading metadata: {repo}/{repo_path}")
        try:
            m=get_hf_file_metadata(hf_hub_url(repo,repo_path),token=self.token,timeout=30)
            result={"size_bytes":int(m.size or 0),"commit_hash":m.commit_hash,"etag":m.etag}; self._emit(f"[HF] Remote size: {result['size_bytes']/1024**3:.2f} GB"); return result
        except Exception as e:
            status=getattr(getattr(e,"response",None),"status_code",None)
            if status in (401,403): raise AuthenticationError(f"Authentication failed for {repo}/{repo_path}") from None
            if status==404: raise NotFoundError(f"File not found: {repo}/{repo_path}") from None
            raise DownloadError(f"Metadata failed for {repo}/{repo_path} ({type(e).__name__})") from None
    def download(self,item,verify_hash=False):
        from huggingface_hub import hf_hub_download
        filename=item.filename if hasattr(item,"filename") else item["filename"]; destination=item.destination if hasattr(item,"destination") else item["destination"]
        repo=item.repo if hasattr(item,"repo") else item["repo"]; repo_path=item.repo_path if hasattr(item,"repo_path") else item["repo_path"]
        target=safe_destination(self.runtime_root,destination,filename); meta=self.metadata(repo,repo_path); limit=self.policy.max_test_mb*1024*1024
        if self.policy.test_mode and meta["size_bytes"]>limit:
            self._emit(f"[SAFETY] BLOCKED {filename}: exceeds TEST limit"); raise LargeDownloadBlocked(f"Large download blocked in TEST mode: {filename} ({meta['size_bytes']} bytes). No payload downloaded.")
        if meta["size_bytes"]>limit and not self.policy.allow_large_downloads:
            self._emit(f"[SAFETY] BLOCKED {filename}: large downloads not authorized"); raise LargeDownloadBlocked(f"Large download requires explicit permission: {filename}. No payload downloaded.")
        if target.is_file() and target.stat().st_size==meta["size_bytes"]:
            self._emit(f"[DOWNLOAD] Reusing complete file: {filename}"); return target,meta,True
        if target.exists(): target.unlink()
        target.parent.mkdir(parents=True,exist_ok=True); self.cache_root.mkdir(parents=True,exist_ok=True)
        self._emit(f"[DOWNLOAD] Starting {filename} ({meta['size_bytes']/1024**3:.2f} GB)")
        # hf_hub_download(local_dir=...) writes large partial files below
        # <local_dir>/.cache/huggingface/download before the final rename. Xet may
        # additionally stage chunks below HF_HOME. Observe all those locations.
        staging_file=self.runtime_root/Path(repo_path)
        local_hf_staging=self.runtime_root/".cache"/"huggingface"/"download"
        def tree_bytes(base):
            if not base.exists(): return 0
            if base.is_file(): return base.stat().st_size
            total=0
            for p in base.rglob("*"):
                try:
                    if p.is_file(): total+=p.stat().st_size
                except (FileNotFoundError,PermissionError): pass
            return total
        def observed_bytes(): return tree_bytes(staging_file)+tree_bytes(local_hf_staging)+tree_bytes(self.cache_root)
        baseline=observed_bytes(); started=time.monotonic(); last_bytes=-1; unchanged_ticks=0
        try:
            with ThreadPoolExecutor(max_workers=1) as pool:
                future=pool.submit(hf_hub_download,repo_id=repo,filename=repo_path,local_dir=self.runtime_root,cache_dir=self.cache_root,token=self.token)
                while not future.done():
                    transferred=max(0,observed_bytes()-baseline); pct=min(99.9,100*transferred/meta["size_bytes"]) if meta["size_bytes"] else 0
                    unchanged_ticks = unchanged_ticks+1 if transferred==last_bytes else 0; last_bytes=transferred
                    elapsed=int(time.monotonic()-started)
                    self._emit(f"[DOWNLOAD] {filename}: ~{transferred/1024**2:.0f} MB / {meta['size_bytes']/1024**2:.0f} MB ({pct:.1f}%) | elapsed {elapsed}s")
                    if transferred==0 and elapsed>=30 and unchanged_ticks%15==0:
                        self._emit("[DOWNLOAD] No observable payload yet: Hugging Face/Xet is still negotiating, allocating, or staging outside the final path. The worker is alive.")
                    time.sleep(2)
                downloaded=Path(future.result())
        except Exception as e:
            status=getattr(getattr(e,"response",None),"status_code",None)
            if status in (401,403): raise AuthenticationError(f"Authentication failed for {repo}/{repo_path}") from None
            if status==404: raise NotFoundError(f"File not found: {repo}/{repo_path}") from None
            raise DownloadError(f"Download failed for {repo}/{repo_path} ({type(e).__name__})") from None
        if downloaded.resolve()!=target and downloaded.is_file(): shutil.move(str(downloaded),target)
        if not target.is_file() or target.stat().st_size!=meta["size_bytes"]: raise DownloadError(f"Downloaded size mismatch: {filename}")
        expected=item.sha256 if hasattr(item,"sha256") else item.get("sha256")
        if verify_hash and expected and file_sha256(target)!=expected: raise DownloadError(f"SHA-256 mismatch: {filename}")
        if filename.endswith(".safetensors") and meta["size_bytes"]>limit: self.large_model_bytes_downloaded+=meta["size_bytes"]
        self._emit(f"[DOWNLOAD] Complete: {filename}")
        return target,meta,False
