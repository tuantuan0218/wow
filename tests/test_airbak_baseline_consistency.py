# test_airbak_baseline_consistency.py — 四源静态基线一致性测试
# 防 iter29/iter85 两类事故：工具间 EXPECTED 漂移（verify_buckets/preverify/bucket_status/manifest 互查）
import re
import pytest
from pathlib import Path

AIRBAK = Path(__file__).resolve().parent.parent / 'tools' / 'airbak'

# 权威值（π-A 14:5x 实测 staging 尺寸 + b1 12-25 重压缩后实测）
AUTHORITATIVE = {
    'b0': 410041742, 'b5': 1875650556, 'b1': 7100964957,
    'b2': 11274760305, 'b3': 8282846746, 'b4': 14462861548,
}
CHUNK = 100663296


def read(p):
    return (AIRBAK / p).read_text(encoding='utf-8', errors='replace')


def test_verify_buckets_expected():
    src = read('verify_buckets.py')
    m = re.search(r"EXPECTED = \{(.*?)\}", src, re.S)
    got = dict(re.findall(r"'(b\d)': (\d+)", m.group(1)))
    assert got == {k: str(v) for k, v in AUTHORITATIVE.items()}, \
        f"verify_buckets EXPECTED 漂移: {got}"


def test_preverify_expmap():
    src = read('preverify_local.ps1')
    m = re.search(r"\$expMap = @\{(.*?)\}", src, re.S)
    got = dict(re.findall(r"(b\d)=(\d+)", m.group(1)))
    assert got == {k: str(v) for k, v in AUTHORITATIVE.items()}, \
        f"preverify_local expMap 漂移: {got}"


def test_bucket_status_meta():
    src = read('bucket_status.ps1')
    got = dict(re.findall(r"\@\{b='(b\d)'; exp=(\d+)\}", src))
    assert got == {k: str(v) for k, v in AUTHORITATIVE.items()}, \
        f"bucket_status meta 漂移: {got}"


def test_eta_report_expected():
    # iter193: eta_report.ps1 为第四处副本（iter16 新增时未入测）
    src = read('eta_report.ps1')
    got = dict(re.findall(r"n='(b\d)';\s*f='[^']+';\s*exp=(\d+)", src))
    assert got == {k: str(v) for k, v in AUTHORITATIVE.items()}, \
        f"eta_report exp 漂移: {got}"


def test_preverify_baseline_map():
    # iter174: preverify 自动对拍 isinstance 基线（π-A 14:5x 预录）；防手改错字
    src = read('preverify_local.ps1')
    m = re.search(r"\$baseMap = @\{(.*?)\}", src, re.S)
    got = dict(re.findall(r"(b\d)='([0-9a-f]{64})'", m.group(1)))
    assert set(got) == {'b2', 'b3', 'b4'}, f"基线表桶不全: {list(got)}"
    assert all(len(v) == 64 for v in got.values())


def test_b1_manifest_sums_to_expected():
    lines = [l.split() for l in read('b1_manifest.txt').splitlines() if l.strip() and not l.startswith('#')]
    sizes = [int(s) for _, s in lines]
    assert len(sizes) == 71
    assert sum(sizes) == AUTHORITATIVE['b1'], f"manifest 总和 {sum(sizes)} != 期望"
    assert all(s == CHUNK for s in sizes[:-1])
    assert 0 < sizes[-1] < CHUNK


@pytest.mark.parametrize("bucket,full,last", [
    ('b2', 112, 471153), ('b3', 82, 28456474), ('b4', 143, 68010220)])
def test_b2b3b4_manifest(bucket, full, last):
    lines = [l.split() for l in read('b2b3b4_manifest.txt').splitlines()
             if l.strip() and not l.startswith('#')]
    rows = [l for l in lines if l[0].startswith(bucket + '_')]
    sizes = [int(s) for _, s in rows]
    n_expect = full + 1
    assert len(sizes) == n_expect, f"{bucket}: {len(sizes)} 块 != {n_expect}"
    assert sum(sizes) == AUTHORITATIVE[bucket], f"{bucket} 总和不符"
    assert sizes[-1] == last, f"{bucket} 末块 {sizes[-1]} != {last}"
