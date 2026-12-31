#!/usr/bin/env python3
"""Lightweight two-layer pre-push scanner for open-source repos.

Layer 1 (Deterministic, always runs first):
  - Runs `gitleaks git` over the pushed commit range if `gitleaks` is installed.
  - Runs a built-in zero-dependency regex scanner over added diff lines and
    commit messages for secrets, PII, hardcoded local home paths, and internal
    hostnames/IPs.

Layer 2 (Super-lightweight model pass via `agy`, runs if warranted):
  - Runs only after Layer 1 passes and only when there are added text lines.
  - Uses `gemini-helium-low` with strict JSON schema output to catch
    unstructured PII, internal/proprietary references, or subtle secrets that
    regexes miss.
  - Bypassable per-push with `SKIP_MODEL_SCAN=1 git push`.

Manual testing:
  python3 -I -B .githooks/scan_push.py --all
  python3 -I -B .githooks/scan_push.py --range HEAD~1..HEAD
"""

from __future__ import annotations

import argparse
import json
import os
import re
import shutil
import subprocess
import sys
import tempfile
from dataclasses import dataclass
from typing import Iterable

ZERO_SHA = "0" * 40
IGNORE_MARKER = "secret-scan: ignore"
MODEL_ID = os.environ.get("SECRET_SCAN_MODEL", "gemini-helium-low")
MODEL_TIMEOUT_SECS = int(os.environ.get("SECRET_SCAN_TIMEOUT", "45"))
MAX_MODEL_DIFF_BYTES = 24_000

SCHEMA = {
    "type": "object",
    "properties": {
        "verdict": {"type": "string", "enum": ["PASS", "BLOCK"]},
        "findings": {
            "type": "array",
            "items": {
                "type": "object",
                "properties": {
                    "file": {"type": "string"},
                    "category": {
                        "type": "string",
                        "enum": ["secret", "pii", "internal_info", "sensitive"],
                    },
                    "reason": {"type": "string"},
                },
                "required": ["file", "category", "reason"],
            },
        },
    },
    "required": ["verdict", "findings"],
}

# Benign placeholder fragments that should not trigger email/path/secret rules.
BENIGN_EMAIL_DOMAINS = (
    "example.com",
    "example.org",
    "example.net",
    "users.noreply.github.com",
    "noreply.github.com",
    "localhost",
)
BENIGN_HOME_USERS = {
    "you",
    "your-user",
    "username",
    "user",
    "alice",
    "bob",
    "runner",
    "example",
    "name",
}
PLACEHOLDER_SECRET_WORDS = (
    "example",
    "placeholder",
    "changeme",
    "your_",
    "your-",
    "dummy",
    "fake",
    "test_",
    "xxxx",
    "0000",
    "redact",
)


@dataclass
class Finding:
    commit: str
    file: str
    rule: str
    snippet: str


def _build_rules() -> list[tuple[str, re.Pattern[str]]]:
    """Construct regex rules without embedding literal self-matching tokens."""
    p_begin = "-----" + "BEGIN "
    p_priv = "PRIVATE KEY" + "-----"
    return [
        ("private-key", re.compile(p_begin + r"[A-Z0-9 ]*" + p_priv)),
        ("aws-access-key", re.compile(r"\b(?:AK" + r"IA|AS" + r"IA)[0-9A-Z]{16}\b")),
        ("github-token", re.compile(r"\b(?:gh[pousr]_" + r"[A-Za-z0-9_]{20,}|github_pat_" + r"[A-Za-z0-9_]{20,})\b")),
        ("gitlab-token", re.compile(r"\bglpat-" + r"[A-Za-z0-9_-]{20,}\b")),
        ("google-api-key", re.compile(r"\bAI" + r"za[0-9A-Za-z_-]{35}\b")),
        ("slack-token", re.compile(r"\bxox[baprs]-" + r"[0-9A-Za-z-]{10,}\b")),
        ("stripe-live-key", re.compile(r"\b[sr]k_live_" + r"[0-9A-Za-z]{20,}\b")),
        ("openai-anthropic-key", re.compile(r"\bsk-(?:ant-|proj-)?" + r"[A-Za-z0-9_-]{24,}\b")),
        ("url-credentials", re.compile(r"https?://[^\s:/@\"'<>]+:[^\s/@\"'<>]+@[^\s/\"'<>]+")),
        (
            "hardcoded-secret-assignment",
            re.compile(
                r"(?i)\b(?:api[_-]?key|secret[_-]?key|access[_-]?token|auth[_-]?token|password|passwd|private[_-]?key)"
                r"\s*[:=]\s*['\"]([^'\"\s]{12,})['\"]"
            ),
        ),
        ("local-macos-home-path", re.compile(r"(?<![A-Za-z0-9_])/" + r"Users/([A-Za-z0-9._-]+)/")),
        ("local-linux-home-path", re.compile(r"(?<![A-Za-z0-9_])/" + r"home/([A-Za-z0-9._-]+)/")),
        ("local-windows-home-path", re.compile(r"[A-Za-z]:\\" + r"Users\\([A-Za-z0-9._-]+)\\")),
        ("email-address", re.compile(r"\b[A-Za-z0-9._%+-]+@([A-Za-z0-9.-]+\.[A-Za-z]{2,})\b")),
        ("ssn-pattern", re.compile(r"\b(?!000|666|9\d\d)\d{3}-(?!00)\d{2}-(?!0000)\d{4}\b")),
        ("internal-hostname", re.compile(r"https?://[A-Za-z0-9.-]+\.(?:corp|internal|local)(?:[:/]|$)")),
        (
            "private-ipv4",
            re.compile(
                r"\b(?:10\.\d{1,3}\.\d{1,3}\.\d{1,3}|"
                r"192\.168\.\d{1,3}\.\d{1,3}|"
                r"172\.(?:1[6-9]|2\d|3[01])\.\d{1,3}\.\d{1,3})\b"
            ),
        ),
    ]


RULES = _build_rules()


def run_git(args: list[str]) -> str:
    res = subprocess.run(
        ["git", *args],
        stdout=subprocess.PIPE,
        stderr=subprocess.PIPE,
        text=True,
        check=False,
    )
    if res.returncode != 0:
        raise RuntimeError(f"git {' '.join(args)} failed: {res.stderr.strip()}")
    return res.stdout


def redact(text: str) -> str:
    cleaned = text.strip()
    if len(cleaned) > 100:
        cleaned = cleaned[:97] + "..."
    return cleaned


def collect_commits_from_stdin(remote_name: str) -> tuple[list[str], list[str]]:
    """Return (commits, gitleaks_log_opts_list) for refs being pushed."""
    commits: list[str] = []
    seen: set[str] = set()
    log_opts: list[str] = []

    raw_lines = sys.stdin.read().splitlines()
    for line in raw_lines:
        parts = line.split()
        if len(parts) != 4:
            continue
        _local_ref, local_sha, _remote_ref, remote_sha = parts
        if local_sha == ZERO_SHA:
            continue  # Branch deletion; nothing pushed.
        if remote_sha == ZERO_SHA:
            # New remote ref: scan commits not already on the target remote.
            rev_args = ["rev-list", local_sha, f"--not", f"--remotes={remote_name}"]
            out = run_git(rev_args).splitlines()
            if out:
                log_opts.append(f"{local_sha} --not --remotes={remote_name}")
        else:
            spec = f"{remote_sha}..{local_sha}"
            out = run_git(["rev-list", spec]).splitlines()
            if out:
                log_opts.append(spec)
        for sha in out:
            if sha not in seen:
                seen.add(sha)
                commits.append(sha)
    return commits, log_opts


def collect_commits_from_range(rev_range: str | None) -> tuple[list[str], list[str]]:
    if rev_range:
        out = run_git(["rev-list", rev_range]).splitlines()
        return out, ([rev_range] if out else [])
    out = run_git(["rev-list", "HEAD"]).splitlines()
    return out, (["HEAD"] if out else [])


def run_gitleaks(log_opts_list: list[str]) -> bool:
    """Run gitleaks if available. Returns True if clean or not installed, False on leak."""
    gitleaks_bin = shutil.which("gitleaks")
    if not gitleaks_bin:
        print("[pre-push] Note: gitleaks not found on PATH; relying on built-in deterministic scanner.", file=sys.stderr)
        return True

    for opts in log_opts_list:
        res = subprocess.run(
            [gitleaks_bin, "git", "--no-banner", "--redact", "--log-opts", opts],
            stdout=subprocess.PIPE,
            stderr=subprocess.STDOUT,
            text=True,
            check=False,
        )
        if res.returncode != 0:
            print("[pre-push] BLOCKED by gitleaks:", file=sys.stderr)
            print(res.stdout.strip(), file=sys.stderr)
            return False
    return True


def is_benign_match(rule: str, match: re.Match[str], line: str) -> bool:
    if IGNORE_MARKER in line:
        return True
    if rule in ("local-macos-home-path", "local-linux-home-path", "local-windows-home-path"):
        user = match.group(1).lower()
        return user in BENIGN_HOME_USERS or user.startswith("<") or user.startswith("$")
    if rule == "email-address":
        domain = match.group(1).lower()
        return any(domain == d or domain.endswith("." + d) for d in BENIGN_EMAIL_DOMAINS)
    if rule == "hardcoded-secret-assignment":
        val = match.group(1).lower()
        if any(w in val for w in PLACEHOLDER_SECRET_WORDS):
            return True
        if val.startswith(("${", "<", "$")):
            return True
    if rule == "url-credentials":
        low = match.group(0).lower()
        if any(w in low for w in ("user:pass@", "<user>:<pass>@", "username:password@")):
            return True
    return False


def extract_added_content(commits: Iterable[str]) -> tuple[list[tuple[str, str, str]], str]:
    """Return ([(commit_short, file_path, added_line), ...], compact_diff_for_model)."""
    added_records: list[tuple[str, str, str]] = []
    model_chunks: list[str] = []
    total_bytes = 0
    truncated = False

    for sha in commits:
        short = sha[:8]
        msg = run_git(["show", "-s", "--format=%B", sha]).strip()
        if msg:
            for mline in msg.splitlines():
                added_records.append((short, "<commit-message>", mline))
            header = f"=== commit {short} message ===\n{msg}\n"
            if total_bytes + len(header.encode("utf-8")) <= MAX_MODEL_DIFF_BYTES:
                model_chunks.append(header)
                total_bytes += len(header.encode("utf-8"))

        diff_out = run_git(["show", "--format=", "--unified=0", "--no-color", "--no-ext-diff", sha])
        current_file = "<unknown>"
        file_lines: list[str] = []

        def flush_file() -> None:
            nonlocal total_bytes, truncated
            if not file_lines or truncated:
                return
            block = f"--- {short} {current_file} ---\n" + "\n".join(file_lines) + "\n"
            bsize = len(block.encode("utf-8"))
            if total_bytes + bsize > MAX_MODEL_DIFF_BYTES:
                remaining = max(0, MAX_MODEL_DIFF_BYTES - total_bytes)
                if remaining > 200:
                    model_chunks.append(block.encode("utf-8")[:remaining].decode("utf-8", errors="ignore"))
                truncated = True
            else:
                model_chunks.append(block)
                total_bytes += bsize

        for raw in diff_out.splitlines():
            if raw.startswith("+++ b/"):
                flush_file()
                current_file = raw[6:]
                file_lines = []
            elif raw.startswith("+++ /dev/null"):
                flush_file()
                current_file = "/dev/null"
                file_lines = []
            elif raw.startswith("+") and not raw.startswith("+++"):
                content = raw[1:]
                added_records.append((short, current_file, content))
                if content.strip():
                    file_lines.append("+" + content)
        flush_file()

    if truncated:
        model_chunks.append("\n[...diff truncated at 24KB for lightweight model scan...]\n")
    return added_records, "".join(model_chunks)


def run_deterministic_regex(added_records: list[tuple[str, str, str]]) -> list[Finding]:
    findings: list[Finding] = []
    for commit, fpath, line in added_records:
        for rule_name, pattern in RULES:
            for m in pattern.finditer(line):
                if is_benign_match(rule_name, m, line):
                    continue
                findings.append(Finding(commit=commit, file=fpath, rule=rule_name, snippet=redact(line)))
                break
    return findings


def run_model_pass(diff_payload: str) -> bool:
    """Run a super-lightweight model check via `agy`. Returns True on PASS, False on BLOCK/error."""
    if os.environ.get("SKIP_MODEL_SCAN", "").strip() in ("1", "true", "yes"):
        print("[pre-push] Model scan skipped (SKIP_MODEL_SCAN=1).", file=sys.stderr)
        return True

    if not diff_payload.strip():
        return True

    agy_bin = shutil.which("agy")
    if not agy_bin:
        print("[pre-push] Note: `agy` CLI not on PATH; skipping lightweight model pass.", file=sys.stderr)
        return True

    prompt = (
        "You are a fast pre-push open-source privacy & secrets gate. "
        "Inspect ONLY the added lines and commit messages below for genuine leaks that must NOT be published "
        "in a public Git repo:\n"
        "- Real API keys, tokens, passwords, private keys, cookies, or private webhook URLs.\n"
        "- Real PII (real person names, personal emails, phone numbers, home addresses, private account/customer IDs, "
        "hardcoded local machine usernames/paths).\n"
        "- Internal/proprietary employer info (internal project codenames, corporate domains, private internal URLs).\n\n"
        "DO NOT block on:\n"
        "- Generic open-source docs, placeholders (`<slug>`, `~/Dev/...`, `example.com`), or public tool names.\n"
        "- Regex rule definitions or scanner logic inside `.githooks/`.\n\n"
        "Return verdict PASS with empty findings unless there is a concrete, genuine leak; otherwise return BLOCK "
        "with concise findings.\n\n"
        "<PUSH_DIFF>\n"
        f"{diff_payload}\n"
        "</PUSH_DIFF>"
    )

    print(f"[pre-push] Running lightweight model scan ({MODEL_ID})...", file=sys.stderr)
    with tempfile.TemporaryDirectory(prefix="prepush-scan-") as tmpdir:
        res = subprocess.run(
            [
                agy_bin,
                "--model",
                MODEL_ID,
                "--disable-slash-commands",
                "--print-timeout",
                f"{MODEL_TIMEOUT_SECS}s",
                "--output-format",
                "json",
                "--json-schema",
                json.dumps(SCHEMA, separators=(",", ":")),
                f"--print={prompt}",
            ],
            cwd=tmpdir,
            stdout=subprocess.PIPE,
            stderr=subprocess.PIPE,
            text=True,
            check=False,
        )

    if res.returncode != 0:
        err = (res.stderr or res.stdout).strip()[:400]
        print(
            f"[pre-push] BLOCKED: lightweight model scan failed (exit {res.returncode}): {err}\n"
            "Retry when online, or bypass ONLY the model pass with: SKIP_MODEL_SCAN=1 git push",
            file=sys.stderr,
        )
        return False

    try:
        envelope = json.loads(res.stdout)
        result = envelope.get("structured_output")
        if not isinstance(result, dict):
            # Fallback: extract JSON from response string if structured_output absent.
            resp = envelope.get("response", "")
            start = resp.rfind("{")
            end = resp.rfind("}")
            result = json.loads(resp[start : end + 1]) if start != -1 and end != -1 else None
        if not isinstance(result, dict) or result.get("verdict") not in ("PASS", "BLOCK"):
            raise ValueError("Missing valid verdict in model output")
    except Exception as exc:
        print(
            f"[pre-push] BLOCKED: could not parse model scan output ({exc}).\n"
            "Retry or run with SKIP_MODEL_SCAN=1 git push after manual review.",
            file=sys.stderr,
        )
        return False

    if result["verdict"] == "BLOCK":
        print("[pre-push] BLOCKED by lightweight model scan:", file=sys.stderr)
        for item in result.get("findings", []):
            print(
                f"  - [{item.get('category', 'sensitive')}] {item.get('file', '?')}: {item.get('reason', '')}",
                file=sys.stderr,
            )
        print(
            "Fix and amend/squash before pushing (or if this is a false positive, re-run with SKIP_MODEL_SCAN=1 git push).",
            file=sys.stderr,
        )
        return False

    print("[pre-push] Model scan passed.", file=sys.stderr)
    return True


def main() -> int:
    parser = argparse.ArgumentParser(description="Pre-push secret & PII scanner.")
    parser.add_argument("--all", action="store_true", help="Scan all commits reachable from HEAD.")
    parser.add_argument("--range", dest="rev_range", help="Scan a specific git revision range (e.g. HEAD~1..HEAD).")
    parser.add_argument("--no-model", action="store_true", help="Run deterministic checks only.")
    parser.add_argument("remote_args", nargs="*", help="Git pre-push hook arguments (remote_name remote_url).")
    args = parser.parse_args()

    if args.no_model:
        os.environ["SKIP_MODEL_SCAN"] = "1"

    try:
        if args.all or args.rev_range:
            commits, log_opts = collect_commits_from_range(args.rev_range)
        else:
            remote_name = args.remote_args[0] if args.remote_args else "origin"
            commits, log_opts = collect_commits_from_stdin(remote_name)
    except Exception as exc:
        print(f"[pre-push] Error collecting commits: {exc}", file=sys.stderr)
        return 1

    if not commits:
        return 0

    print(f"[pre-push] Scanning {len(commits)} commit(s) for secrets/PII/sensitive info...", file=sys.stderr)

    # Layer 1a: gitleaks
    if not run_gitleaks(log_opts):
        return 1

    # Layer 1b: built-in deterministic scanner
    added_records, model_payload = extract_added_content(commits)
    findings = run_deterministic_regex(added_records)
    if findings:
        print(f"[pre-push] BLOCKED by deterministic scanner ({len(findings)} finding(s)):", file=sys.stderr)
        for f in findings[:25]:
            print(f"  - [{f.rule}] {f.commit} {f.file}: {f.snippet}", file=sys.stderr)
        if len(findings) > 25:
            print(f"  ... and {len(findings) - 25} more.", file=sys.stderr)
        print(
            f"Remove the sensitive data from git history before pushing (or annotate intentional test lines with `{IGNORE_MARKER}`).",
            file=sys.stderr,
        )
        return 1

    print("[pre-push] Deterministic checks passed.", file=sys.stderr)

    # Layer 2: super-lightweight model pass
    if not run_model_pass(model_payload):
        return 1

    return 0


if __name__ == "__main__":
    raise SystemExit(main())
