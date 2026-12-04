#!/usr/bin/env python3
"""Kaggle Guardian v1 — keep long Kaggle training runs from dying silently.

Why this exists: on 3 Dec 2026 a 3-seed FL-IDS pilot run died mid-training
on Kaggle and every result was lost, because nothing was saved anywhere
until the very end of the whole run. The guardian runs the experiment ONE
SEED AT A TIME and, after every seed finishes, zips that seed's results
and uploads the zip to a GitHub branch. If the Kaggle session dies, the
seeds that already finished are safe on GitHub, and re-running the
guardian SKIPS them and continues with the next seed.

What it does NOT do (v1): it cannot restart a dead Kaggle session by
itself — that still needs a live browser or a human to press Run again.
What it guarantees: a re-run never redoes a seed whose zip is already
on GitHub.

Usage (in a Kaggle notebook, after cloning the repo):
    python guardian.py --config configs/pilot-2dataset.yaml \
        --run-name pilot-3seed --repo montaherul2/FL-IDS

The GitHub token comes from the GITHUB_TOKEN environment variable. On
Kaggle, add it as a Kaggle Secret (never paste it into a cell, never
write it to any file). In this sandbox the stored connector token is
used instead, so the same code can be tested here without a token.

Auth note: git push cannot use the stored token (it needs Basic auth
and the stored token only works as a Bearer for the API), so all
uploads go through the Git Data API: blob -> tree -> commit -> ref.
Each upload reads the branch head fresh first, so a re-run can never
commit a stale tree.

Standard library only — no pip installs needed in a bare Kaggle session.
"""

import argparse
import base64
import hashlib
import json
import os
import re
import shutil
import subprocess
import sys
import time
import urllib.error
import urllib.request
import zipfile
from datetime import datetime, timezone
from pathlib import Path

VERSION = "1.0.0"
DEFAULT_HEARTBEAT_SECONDS = 300
MAX_SEED_ATTEMPTS = 2
STATUS_FILENAME = "guardian-status.json"


def log(msg):
    print(f"[guardian] {msg}", flush=True)


def utcnow():
    return datetime.now(timezone.utc).isoformat().replace("+00:00", "Z")


# --------------------------------------------------------------------------
# Config reading (PyYAML when available, tiny regex fallback otherwise).
# The framework config is YAML; we only need three values out of it.
# --------------------------------------------------------------------------

def load_config_values(config_path):
    text = Path(config_path).read_text(encoding="utf-8")
    values = {}
    try:
        import yaml  # noqa: PLC0415  (only needed if installed)

        data = yaml.safe_load(text) or {}
        seeds = (data.get("reproducibility") or {}).get("seeds")
        project = data.get("project") or {}
        if seeds:
            values["seeds"] = [int(s) for s in seeds]
        if project.get("output_dir"):
            values["output_dir"] = str(project["output_dir"])
        if project.get("name"):
            values["project_name"] = str(project["name"])
    except Exception:
        values = {}
    if "seeds" not in values:
        match = re.search(r"seeds:\s*\[([0-9,\s]+)\]", text)
        if not match:
            raise ValueError(f"could not find reproducibility.seeds in {config_path}")
        values["seeds"] = [int(s) for s in match.group(1).split(",") if s.strip()]
    if "output_dir" not in values:
        match = re.search(r"output_dir:\s*(\S+)", text)
        if not match:
            raise ValueError(f"could not find project.output_dir in {config_path}")
        values["output_dir"] = match.group(1).strip().strip('"').strip("'")
    if "project_name" not in values:
        match = re.search(r"^\s*name:\s*(\S+)", text, re.MULTILINE)
        values["project_name"] = match.group(1).strip() if match else "run"
    return values


# --------------------------------------------------------------------------
# GitHub client (Git Data API). Two auth modes:
#   1. GITHUB_TOKEN env var -> Basic auth (this is the Kaggle mode;
#      the token is a classic PAT added as a Kaggle Secret).
#   2. No env token -> the stored connector surrogate (sandbox mode,
#      for testing here; never available on Kaggle).
# The token is never printed, never written to any file, never put in
# the status file.
# --------------------------------------------------------------------------

class GitHub:
    def __init__(self, repo, token=None):
        if "/" not in repo:
            raise ValueError("--repo must look like owner/name")
        self.owner, self.name = repo.split("/", 1)
        self.api = f"https://api.github.com/repos/{self.owner}/{self.name}"
        self.token = token or os.environ.get("GITHUB_TOKEN") or ""
        self.use_surrogate = not self.token
        self._surrogate = None
        if self.use_surrogate:
            sys.path.insert(0, "/opt/muse/skills/custom-connector-setup/bin")
            from dynamic_credentials import add_surrogate_to_request  # noqa: PLC0415

            self._surrogate = add_surrogate_to_request
            log("GitHub auth: stored connector token (sandbox mode)")
        else:
            log("GitHub auth: GITHUB_TOKEN env var (Basic auth)")

    def request(self, method, url, payload=None, timeout=300, retries=3):
        body = json.dumps(payload).encode() if payload is not None else None
        last = (0, {"_error": "no attempt"})
        for attempt in range(retries + 1):
            req = urllib.request.Request(url, data=body, method=method)
            req.add_header("Accept", "application/vnd.github+json")
            req.add_header("X-GitHub-Api-Version", "2022-11-28")
            if body is not None:
                req.add_header("Content-Type", "application/json")
            if self.use_surrogate:
                self._surrogate(
                    req, "custom.github",
                    allowed_hosts=[
                        "api.github.com", "github.com",
                        "objects.githubusercontent.com",
                        "media.githubusercontent.com",
                        "github-cloud.githubusercontent.com",
                    ],
                )
            else:
                raw = f"{self.owner}:{self.token}".encode()
                req.add_header("Authorization", "Basic " + base64.b64encode(raw).decode())
            try:
                with urllib.request.build_opener().open(req, timeout=timeout) as resp:
                    return resp.status, json.loads(resp.read() or b"{}")
            except urllib.error.HTTPError as err:
                raw = err.read().decode("utf-8", "replace")[:400]
                last = (err.code, {"_error": raw})
                if err.code in (502, 503, 504) and attempt < retries:
                    wait = 15 * (2 ** attempt)
                    log(f"transient {err.code}; retry {attempt + 1}/{retries} in {wait}s")
                    time.sleep(wait)
                    continue
                return last
            except (urllib.error.URLError, TimeoutError) as err:
                last = (0, {"_error": str(err)[:300]})
                if attempt < retries:
                    wait = 15 * (2 ** attempt)
                    log(f"network error ({err}); retry {attempt + 1}/{retries} in {wait}s")
                    time.sleep(wait)
                    continue
                return last
        return last

    def branch_head(self, branch):
        status, ref = self.request("GET", f"{self.api}/git/refs/heads/{branch}", timeout=60)
        if status == 200:
            return ref["object"]["sha"]
        if status == 404:
            return None
        raise RuntimeError(f"cannot read branch {branch}: {status} {ref}")

    def main_head(self):
        status, ref = self.request("GET", f"{self.api}/git/refs/heads/main", timeout=60)
        if status != 200:
            raise RuntimeError(f"cannot read main HEAD: {status} {ref}")
        return ref["object"]["sha"]

    def create_branch(self, branch, base_sha):
        status, ref = self.request(
            "POST", f"{self.api}/git/refs",
            {"ref": f"refs/heads/{branch}", "sha": base_sha}, timeout=120,
        )
        if status != 201:
            raise RuntimeError(f"cannot create branch {branch}: {status} {ref}")
        log(f"branch {branch} created from main {base_sha[:12]}")
        return ref["object"]["sha"]

    def delete_branch(self, branch):
        status, resp = self.request(
            "DELETE", f"{self.api}/git/refs/heads/{branch}", timeout=60)
        if status not in (204, 404):
            raise RuntimeError(f"cannot delete branch {branch}: {status} {resp}")
        log(f"branch {branch} deleted (status {status})")

    def get_file(self, branch, path):
        """File contents from a branch via the contents API, or None."""
        status, resp = self.request(
            "GET", f"{self.api}/contents/{path}?ref={branch}", timeout=60)
        if status == 404:
            return None
        if status != 200:
            raise RuntimeError(f"cannot read {path} on {branch}: {status} {resp}")
        if resp.get("type") != "file":
            return None
        return base64.b64decode(resp["content"])

    def list_paths(self, branch):
        """All files on the branch (recursive tree): path -> blob size."""
        head = self.branch_head(branch)
        if not head:
            return {}
        status, tree = self.request(
            "GET", f"{self.api}/git/trees/{head}?recursive=1", timeout=120)
        if status != 200:
            raise RuntimeError(f"cannot list tree of {branch}: {status} {tree}")
        if tree.get("truncated"):
            log("WARNING: branch tree listing truncated; resume check may miss files")
        return {entry["path"]: entry.get("size", 0)
                for entry in tree.get("tree", []) if entry["type"] == "blob"}

    def upload_files(self, branch, files, message, author):
        """Upload several files in ONE commit. `files` maps repo path ->
        bytes. Reads the branch head fresh every time, so a re-run can
        never build on a stale tree. Returns the new commit sha."""
        head = self.branch_head(branch)
        if not head:
            raise RuntimeError(f"branch {branch} does not exist")
        status, commit = self.request("GET", f"{self.api}/git/commits/{head}", timeout=60)
        if status != 200:
            raise RuntimeError(f"cannot read head commit of {branch}: {status} {commit}")
        base_tree = commit["tree"]["sha"]
        entries = []
        for path, content in files.items():
            blob_sha = hashlib.sha1(b"blob %d\0" % len(content) + content).hexdigest()
            status, resp = self.request(
                "POST", f"{self.api}/git/blobs",
                {"content": base64.b64encode(content).decode(), "encoding": "base64"},
                timeout=600,
            )
            if status != 201:
                raise RuntimeError(f"blob upload failed for {path}: {status} {resp}")
            if resp.get("sha") != blob_sha:
                raise RuntimeError(f"blob sha mismatch for {path}")
            entries.append({"path": path, "mode": "100644", "type": "blob", "sha": resp["sha"]})
            log(f"  blob {path} ({len(content)} B) sha {resp['sha'][:12]}")
        status, tree = self.request(
            "POST", f"{self.api}/git/trees",
            {"base_tree": base_tree, "tree": entries}, timeout=300)
        if status != 201:
            raise RuntimeError(f"tree build failed: {status} {tree}")
        status, new_commit = self.request(
            "POST", f"{self.api}/git/commits",
            {"message": message, "tree": tree["sha"], "parents": [head],
             "author": author, "committer": author}, timeout=120)
        if status != 201:
            raise RuntimeError(f"commit failed: {status} {new_commit}")
        status, ref = self.request(
            "PATCH", f"{self.api}/git/refs/heads/{branch}",
            {"sha": new_commit["sha"], "force": False}, timeout=120)
        if status != 200:
            raise RuntimeError(f"ref update failed for {branch}: {status} {ref}")
        return new_commit["sha"]


# --------------------------------------------------------------------------
# Status file — the single source of truth for what is done. Lives locally
# in the state dir and on the branch root as guardian-status.json.
# --------------------------------------------------------------------------

def new_status(run_name, repo, branch, config, seeds):
    now = utcnow()
    return {
        "guardian": f"kaggle-guardian v{VERSION}",
        "run_name": run_name,
        "repo": repo,
        "branch": branch,
        "config": str(config),
        "seeds": seeds,
        "created_utc": now,
        "updated_utc": now,
        "last_heartbeat_utc": now,
        "current_seed": None,
        "current_seed_started_utc": None,
        "seeds_done": {},      # seed -> {run_id, zip, zip_bytes, zip_blob_sha, commit, finished_utc}
        "seeds_failed": {},    # seed -> {error, attempts, at_utc}
        "seeds_upload_failed": {},  # seed -> {run_id, zip_local, zip_bytes, error, at_utc}
    }


def status_bytes(status):
    return json.dumps(status, indent=2, sort_keys=True).encode()


# --------------------------------------------------------------------------
# Zipping one seed's results.
# The framework writes a seed's run into results/<name>/raw/<run_id>/
# (config.yaml, stage files, training/experiment_summary.csv, ...).
# The zip also snapshots the shared tables/ + reports/ as they stand
# right after that seed, so each zip is self-contained evidence.
# --------------------------------------------------------------------------

def zip_seed_results(output_dir, run_id, zip_path):
    output_dir = Path(output_dir)
    run_dir = output_dir / "raw" / run_id
    if not run_dir.is_dir():
        raise FileNotFoundError(f"run dir missing: {run_dir}")
    with zipfile.ZipFile(zip_path, "w", zipfile.ZIP_DEFLATED) as zf:
        for file_path in sorted(run_dir.rglob("*")):
            if file_path.is_file():
                zf.write(file_path, file_path.relative_to(output_dir))
        for shared in ("tables", "reports"):
            shared_dir = output_dir / shared
            if shared_dir.is_dir():
                for file_path in sorted(shared_dir.rglob("*")):
                    if file_path.is_file():
                        zf.write(file_path, file_path.relative_to(output_dir))
    return zip_path


def parse_run_id(seed_log):
    match = re.search(r"Run ID:\s*(\S+)", seed_log)
    return match.group(1) if match else None


def newest_run_dir(output_dir):
    raw_dir = Path(output_dir) / "raw"
    if not raw_dir.is_dir():
        return None
    dirs = [d for d in raw_dir.iterdir() if d.is_dir()]
    if not dirs:
        return None
    return max(dirs, key=lambda d: d.stat().st_mtime).name


def seed_success(output_dir, run_id):
    """A seed counts as done only if the train AND evaluate stages both
    completed and the summary CSV exists. Exit code 0 alone is not
    enough — a crash mid-report would otherwise be counted as done."""
    run_dir = Path(output_dir) / "raw" / run_id
    for stage in ("train", "evaluate"):
        stage_file = run_dir / f"stage_{stage}.json"
        if not stage_file.is_file():
            return False, f"missing stage_{stage}.json"
        try:
            if json.loads(stage_file.read_text(encoding="utf-8")).get("status") != "completed":
                return False, f"stage_{stage} not completed"
        except (json.JSONDecodeError, OSError) as err:
            return False, f"unreadable stage_{stage}.json: {err}"
    summary = run_dir / "training" / "experiment_summary.csv"
    if not summary.is_file():
        return False, "missing training/experiment_summary.csv"
    return True, ""


# --------------------------------------------------------------------------
# One seed: run the framework, heartbeat while it runs, zip + upload.
# --------------------------------------------------------------------------

class Guardian:
    def __init__(self, args, cfg_values):
        self.args = args
        self.cfg = cfg_values
        self.workdir = Path(args.workdir).resolve()
        self.output_dir = self.workdir / cfg_values["output_dir"]
        self.state_dir = self.workdir / ".guardian" / args.run_name
        self.state_dir.mkdir(parents=True, exist_ok=True)
        self.local_status_path = self.state_dir / STATUS_FILENAME
        self.branch = args.branch or f"results/guardian/{args.run_name}"
        self.zip_prefix = f"results/guardian/{args.run_name}"
        self.author = {"name": args.author_name,
                       "email": args.author_email}
        self.gh = GitHub(args.repo)
        self.status = None
        self.last_heartbeat_upload = 0.0

    # -- status handling ---------------------------------------------------

    def save_local_status(self):
        self.status["updated_utc"] = utcnow()
        self.local_status_path.write_bytes(status_bytes(self.status))

    def upload_status(self, message):
        # Refresh the timestamps inside the bytes being uploaded, so
        # the remote copy never carries a stale heartbeat time.
        self.status["last_heartbeat_utc"] = utcnow()
        self.status["updated_utc"] = utcnow()
        commit = self.gh.upload_files(
            self.branch, {STATUS_FILENAME: status_bytes(self.status)},
            message, self.author)
        self.last_heartbeat_upload = time.time()
        self.save_local_status()
        return commit

    def heartbeat(self, force=False):
        now = time.time()
        if not force and now - self.last_heartbeat_upload < self.args.heartbeat_seconds:
            return
        self.status["last_heartbeat_utc"] = utcnow()
        self.save_local_status()
        try:
            self.upload_status(f"Guardian heartbeat: {self.args.run_name} "
                               f"(seed {self.status['current_seed']} running)")
            log("heartbeat uploaded")
        except Exception as err:  # heartbeat must never kill a running seed
            log(f"WARNING: heartbeat upload failed ({err}); run continues")
            # Back off until the next interval instead of retrying every poll.
            self.last_heartbeat_upload = time.time()

    # -- resume ------------------------------------------------------------

    def load_remote_status(self):
        head = self.gh.branch_head(self.branch)
        if not head:
            log(f"branch {self.branch} does not exist yet; creating from main")
            self.gh.create_branch(self.branch, self.gh.main_head())
            return None
        raw = self.gh.get_file(self.branch, STATUS_FILENAME)
        if raw is None:
            log(f"branch {self.branch} exists but has no {STATUS_FILENAME}; starting fresh")
            return None
        try:
            status = json.loads(raw.decode())
        except (json.JSONDecodeError, UnicodeDecodeError) as err:
            log(f"WARNING: remote status unreadable ({err}); starting fresh")
            return None
        if status.get("run_name") != self.args.run_name:
            log(f"WARNING: remote status is for run {status.get('run_name')!r}, "
                f"not {self.args.run_name!r}; starting fresh")
            return None
        return status

    def verify_done_seeds(self, branch_files):
        """A seed is only really done if its zip is on the branch.
        Anything the status claims but the branch lacks goes back to
        pending (the honest behaviour after a half-finished upload).
        The reverse also holds: a zip that IS on the branch but missing
        from the status (session died between the zip commit and the
        status commit) is recovered as done instead of re-run."""
        for seed in list(self.status["seeds_done"]):
            info = self.status["seeds_done"][seed]
            if info.get("zip") not in branch_files:
                log(f"seed {seed}: status says done but zip {info.get('zip')} "
                    f"is missing on the branch — back to pending")
                del self.status["seeds_done"][seed]
        zip_re = re.compile(
            rf"^{re.escape(self.zip_prefix)}/{re.escape(self.args.run_name)}"
            r"-seed-(\d+)-(\S+)\.zip$")
        for path, size in branch_files.items():
            match = zip_re.match(path)
            if not match:
                continue
            seed, run_id = match.group(1), match.group(2)
            if seed in self.status["seeds_done"]:
                continue
            log(f"seed {seed}: zip {path} is on the branch but not in the "
                f"status — recovering as done (session must have died "
                f"between the zip commit and the status commit)")
            self.status["seeds_done"][seed] = {
                "run_id": run_id, "zip": path, "zip_bytes": size,
                "zip_blob_sha": None, "commit": "recovered from branch tree",
                "finished_utc": utcnow()}
            self.status["seeds_failed"].pop(seed, None)
            self.status["seeds_upload_failed"].pop(seed, None)

    # -- one seed ----------------------------------------------------------

    def run_one_seed(self, seed):
        seed_key = str(seed)
        attempts = self.status["seeds_failed"].get(seed_key, {}).get("attempts", 0)
        if seed_key in self.status["seeds_upload_failed"]:
            attempts = max(attempts, self.status["seeds_upload_failed"][seed_key].get("attempts", 0))
        self.status["current_seed"] = seed
        self.status["current_seed_started_utc"] = utcnow()
        self.save_local_status()
        # Record the seed start on GitHub right away, so the remote
        # status always shows which seed is running — even if the
        # session dies seconds later, before any heartbeat is due.
        try:
            self.upload_status(f"Guardian: {self.args.run_name} seed {seed} started")
        except Exception as err:
            log(f"WARNING: seed-start status upload failed ({err}); run continues")
        log(f"seed {seed}: starting (attempt {attempts + 1})")
        seed_log_path = self.state_dir / f"seed-{seed}.log"
        cmd = [sys.executable, self.args.runner, "--config", str(self.args.config),
               "--stage", "all", "--set", f"reproducibility.seeds=[{seed}]"]
        log(f"seed {seed}: {' '.join(cmd)}")
        with open(seed_log_path, "w", encoding="utf-8") as log_file:
            proc = subprocess.Popen(cmd, cwd=str(self.workdir),
                                    stdout=log_file, stderr=subprocess.STDOUT, text=True)
            try:
                while proc.poll() is None:
                    self.heartbeat()
                    time.sleep(5)
            except KeyboardInterrupt:
                proc.terminate()
                proc.wait(timeout=60)
                raise
        log_text = seed_log_path.read_text(encoding="utf-8", errors="replace")
        tail = "\n".join(log_text.splitlines()[-25:])
        if proc.returncode != 0:
            error = f"runner exited with code {proc.returncode}\n{tail[-1500:]}"
            log(f"seed {seed}: FAILED (exit {proc.returncode})")
            self.status["seeds_failed"][seed_key] = {
                "error": error, "attempts": attempts + 1, "at_utc": utcnow()}
            self.status["current_seed"] = None
            self.save_local_status()
            return False
        run_id = parse_run_id(log_text) or newest_run_dir(self.output_dir)
        if not run_id:
            error = "runner exited 0 but no Run ID found and no run dir exists\n" + tail[-1500:]
            log(f"seed {seed}: FAILED ({error.splitlines()[0]})")
            self.status["seeds_failed"][seed_key] = {
                "error": error, "attempts": attempts + 1, "at_utc": utcnow()}
            self.status["current_seed"] = None
            self.save_local_status()
            return False
        ok, reason = seed_success(self.output_dir, run_id)
        if not ok:
            error = f"runner exited 0 but seed is incomplete: {reason}\n{tail[-1500:]}"
            log(f"seed {seed}: FAILED ({reason})")
            self.status["seeds_failed"][seed_key] = {
                "error": error, "attempts": attempts + 1, "at_utc": utcnow()}
            self.status["current_seed"] = None
            self.save_local_status()
            return False
        log(f"seed {seed}: finished, run_id {run_id}")
        zip_name = f"{self.args.run_name}-seed-{seed}-{run_id}.zip"
        zip_path = self.state_dir / zip_name
        zip_seed_results(self.output_dir, run_id, zip_path)
        zip_bytes = zip_path.stat().st_size
        log(f"seed {seed}: zipped {zip_name} ({zip_bytes} B)")
        return self.upload_seed(seed, run_id, zip_path, zip_name, zip_bytes, attempts)

    def upload_seed(self, seed, run_id, zip_path, zip_name, zip_bytes, attempts):
        """Two commits, in this order, so the two can never disagree for
        long: (1) the zip alone, (2) the status naming that zip with its
        real commit sha. If the session dies between them, the resume
        scan finds the orphan zip on the branch and marks the seed
        done instead of re-running it."""
        seed_key = str(seed)
        zip_repo_path = f"{self.zip_prefix}/{zip_name}"
        zip_content = zip_path.read_bytes()
        blob_sha = hashlib.sha1(b"blob %d\0" % len(zip_content) + zip_content).hexdigest()
        self.status["seeds_upload_failed"].pop(seed_key, None)
        self.save_local_status()
        try:
            zip_commit = self.gh.upload_files(
                self.branch, {zip_repo_path: zip_content},
                f"Guardian: {self.args.run_name} seed {seed} results "
                f"(run {run_id}, {zip_bytes} B)",
                self.author)
        except Exception as err:
            log(f"seed {seed}: ran OK but ZIP UPLOAD FAILED ({err}); zip kept locally at {zip_path}")
            self.status["seeds_upload_failed"][seed_key] = {
                "run_id": run_id, "zip_local": str(zip_path),
                "zip_repo_path": zip_repo_path, "zip_bytes": zip_bytes,
                "error": str(err)[:500], "attempts": attempts + 1, "at_utc": utcnow()}
            self.status["current_seed"] = None
            self.save_local_status()
            return False
        self.status["seeds_done"][seed_key] = {
            "run_id": run_id, "zip": zip_repo_path, "zip_bytes": zip_bytes,
            "zip_blob_sha": blob_sha, "commit": zip_commit, "finished_utc": utcnow()}
        self.status["current_seed"] = None
        self.save_local_status()
        try:
            self.upload_status(f"Guardian: {self.args.run_name} seed {seed} done "
                               f"(run {run_id})")
        except Exception as err:
            log(f"WARNING: seed {seed} zip is safe on GitHub (commit {zip_commit[:12]}), "
                f"but the status upload failed ({err}); the resume scan will recover it")
        log(f"seed {seed}: uploaded to {self.branch} commit {zip_commit[:12]}")
        return True

    def flush_pending_uploads(self):
        """End of run: retry uploading any seed that ran OK but whose
        zip never reached GitHub (and whose local zip still exists)."""
        for seed_key, info in list(self.status["seeds_upload_failed"].items()):
            zip_path = Path(info["zip_local"])
            if not zip_path.is_file():
                log(f"seed {seed_key}: local zip gone ({zip_path}); "
                    f"it will be re-run next time, not re-uploaded")
                continue
            log(f"seed {seed_key}: retrying upload of local zip {zip_path.name}")
            try:
                ok = self.upload_seed(int(seed_key), info["run_id"], zip_path,
                                      zip_path.name, info["zip_bytes"],
                                      info.get("attempts", 0))
                if ok:
                    log(f"seed {seed_key}: retry upload succeeded")
            except Exception as err:
                log(f"seed {seed_key}: retry upload failed ({err}); giving up for now")

    # -- main flow ---------------------------------------------------------

    def run(self):
        seeds = self.args.seeds or self.cfg["seeds"]
        if self.args.dry_run:
            log(f"DRY RUN: would run seeds {seeds} from {self.args.config}")
            log(f"  output_dir: {self.output_dir}")
            log(f"  branch: {self.branch}")
            log(f"  runner: {self.args.runner}")
            return 0
        remote = self.load_remote_status()
        if remote is not None:
            self.status = remote
            self.verify_done_seeds(self.gh.list_paths(self.branch))
            done = sorted(self.status["seeds_done"], key=int)
            log(f"resuming: seeds already done on GitHub: {done or 'none'}")
        else:
            self.status = new_status(
                self.args.run_name, self.args.repo, self.branch,
                self.args.config, seeds)
            self.save_local_status()
            self.upload_status(f"Guardian: start {self.args.run_name} "
                               f"(seeds {seeds})")
            log(f"started new run {self.args.run_name} on branch {self.branch}")
        failed_any = False
        for seed in seeds:
            seed_key = str(seed)
            if seed_key in self.status["seeds_done"]:
                log(f"seed {seed}: already done on GitHub — skipping")
                continue
            failed_info = self.status["seeds_failed"].get(seed_key, {})
            if failed_info.get("attempts", 0) >= MAX_SEED_ATTEMPTS:
                log(f"seed {seed}: already failed {failed_info['attempts']} times — "
                    f"skipping (fix the cause and clear the status to retry)")
                failed_any = True
                continue
            if seed_key in self.status["seeds_upload_failed"]:
                info = self.status["seeds_upload_failed"][seed_key]
                zip_path = Path(info["zip_local"])
                if zip_path.is_file() and zip_path.stat().st_size == info["zip_bytes"]:
                    log(f"seed {seed}: local zip still here, uploading it instead of re-running")
                    ok = self.upload_seed(seed, info["run_id"], zip_path,
                                          zip_path.name, info["zip_bytes"],
                                          info.get("attempts", 0))
                    if not ok:
                        failed_any = True
                    continue
                log(f"seed {seed}: local zip gone; re-running the seed")
                del self.status["seeds_upload_failed"][seed_key]
            try:
                ok = self.run_one_seed(seed)
            except KeyboardInterrupt:
                self.status["current_seed"] = None
                self.save_local_status()
                try:
                    self.upload_status(f"Guardian: {self.args.run_name} "
                                       f"interrupted during seed {seed}")
                except Exception:
                    pass
                log("interrupted; status saved")
                return 130
            if not ok:
                failed_any = True
        self.flush_pending_uploads()
        self.status["current_seed"] = None
        self.save_local_status()
        try:
            self.upload_status(f"Guardian: {self.args.run_name} finished "
                               f"({len(self.status['seeds_done'])}/{len(seeds)} seeds done)")
        except Exception as err:
            log(f"WARNING: final status upload failed ({err})")
        done = sorted(self.status["seeds_done"], key=int)
        log(f"done. seeds on GitHub: {done}")
        if self.status["seeds_failed"]:
            log(f"seeds failed: {sorted(self.status['seeds_failed'], key=int)}")
        if self.status["seeds_upload_failed"]:
            log(f"seeds ran but not uploaded: {sorted(self.status['seeds_upload_failed'], key=int)}")
        return 1 if failed_any or self.status["seeds_upload_failed"] else 0


def main(argv=None):
    parser = argparse.ArgumentParser(
        description="Kaggle Guardian — one seed at a time, saved to GitHub after every seed.")
    parser.add_argument("--config", required=True, help="framework config YAML")
    parser.add_argument("--run-name", required=True, help="short name for this run")
    parser.add_argument("--repo", required=True, help="GitHub repo as owner/name")
    parser.add_argument("--branch", default=None,
                        help="results branch (default: results/guardian/<run-name>)")
    parser.add_argument("--runner", default="scripts/run_experiments.py",
                        help="experiment runner script (same CLI as run_experiments.py)")
    parser.add_argument("--workdir", default=".",
                        help="repo checkout dir (default: current dir)")
    parser.add_argument("--seeds", default=None,
                        help="comma-separated seed override, e.g. 42,123,2026")
    parser.add_argument("--heartbeat-seconds", type=int, default=DEFAULT_HEARTBEAT_SECONDS,
                        help="upload a heartbeat status every N seconds (default 300)")
    parser.add_argument("--author-name", default=None,
                        help="git commit author name (default: repo owner)")
    parser.add_argument("--author-email", default=None,
                        help="git commit author email")
    parser.add_argument("--dry-run", action="store_true",
                        help="print the plan and exit without running or uploading")
    args = parser.parse_args(argv)
    args.seeds = [int(s) for s in args.seeds.split(",")] if args.seeds else None
    owner = args.repo.split("/", 1)[0]
    args.author_name = args.author_name or owner
    args.author_email = args.author_email or f"{owner}@users.noreply.github.com"
    try:
        cfg_values = load_config_values(Path(args.workdir) / args.config)
    except (OSError, ValueError) as err:
        log(f"ERROR: cannot read config: {err}")
        return 2
    if args.seeds is None:
        log(f"seeds from config: {cfg_values['seeds']}")
    if not os.environ.get("GITHUB_TOKEN"):
        log("note: GITHUB_TOKEN is not set; trying the stored connector token "
            "(works in the sandbox, not on Kaggle)")
    guardian = Guardian(args, cfg_values)
    try:
        return guardian.run()
    except RuntimeError as err:
        log(f"ERROR: {err}")
        return 2


if __name__ == "__main__":
    raise SystemExit(main())
