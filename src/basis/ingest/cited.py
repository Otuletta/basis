"""What a paper cites outside its folder: found in its text, fetched only from open data and code archives.

Nothing here searches the web: every address comes from the paper, its supplements or the folder README.
Only repositories of data, code and supplements, and direct links to data or code files, are contacted;
sites of comments on papers or assessments of them are refused.
"""

import asyncio
import hashlib
import ipaddress
import json
import re
import socket
import uuid
from collections.abc import Awaitable, Callable, Iterator
from dataclasses import dataclass, field
from pathlib import Path, PurePosixPath
from types import TracebackType
from typing import Any
from urllib.parse import quote, unquote, urlsplit

import httpx2

from basis import __version__
from basis.ingest.archives import archive_suffix, safe_path
from basis.ingest.data import DELIMITED_TEXT, TABULAR
from basis.ingest.folder import CODE_LANGUAGES, Entry, assessment_name, file_sha256, folder_hashes
from basis.lang import Labels, t
from basis.sources import (
    DOWNLOADS,
    BlockKind,
    CitedResource,
    CitedStatus,
    DocRole,
    FetchedFile,
    PaperFolder,
)

FILE_LIMIT = 25_000_000
PAPER_LIMIT = 150_000_000
FILES_PER_PAPER = 300
SECONDS_PER_PAPER = 120.0
_RESTORE_SECONDS = 2 * SECONDS_PER_PAPER
_FETCHED_PER_PAPER = 12
_REPOSITORIES_PER_PAPER = 3
_LISTED_PER_KIND = 5
_LISTED = 40
_API_LIMIT = 20_000_000
_REDIRECTS = 5
_PARALLEL = 6
_OSF_PAGES = 30

_URL = re.compile(
    r"(?:https?://|www\.)[^\s<>\"'`]+|\b(?:github\.com|osf\.io|zenodo\.org|figshare\.com)/[^\s<>\"'`]+", re.I
)
_DOI = re.compile(r"\b10\.\d{4,9}/[^\s<>\"'`]+")
_ACCESSIONS = (
    (re.compile(r"\bGSE\d{3,8}\b"), "geo"),
    (re.compile(r"\b(?:PRJNA|PRJEB|PRJDB|SRP|ERP|DRP|SRR|ERR|SRX)\d{4,}\b"), "sra"),
    (re.compile(r"\bphs\d{6}(?:\.v\d+\.p\d+)?\b"), "dbgap"),
    (re.compile(r"\bEGA[SD]\d{11}\b"), "ega"),
    (re.compile(r"\bsyn\d{6,9}\b"), "synapse"),
    (re.compile(r"\bE-[A-Z]{4}-\d+\b"), "arrayexpress"),
)
_PMCID = re.compile(r"PMCID:?\s*(PMC\d{5,9})")
_TRAILING = ".,;:!?)]}>'\""
_CONTINUES = re.compile(r" ([A-Za-z0-9][\w\-./]*)")
_AVAILABLE = re.compile(
    r"availab|deposit|accessible|can be (?:found|obtained|downloaded)|source code|our code|custom code"
    r"|\bcode (?:is|are|for|to|used|that)\b|\b(?:code|data)\s*:|\bscripts?\b|reproduc|disponible|depositad"
    r"|c[óo]digo",
    re.I,
)
_CODE_KINDS = {"github", "gitlab", "bitbucket", "web"}
_GITHUB_RESERVED = {
    "about",
    "apps",
    "collections",
    "explore",
    "features",
    "login",
    "marketplace",
    "orgs",
    "pricing",
    "search",
    "settings",
    "site",
    "sponsors",
    "topics",
}
_ASSESSMENT_HOSTS = (
    "pubpeer.com",
    "retractionwatch.com",
    "retractiondatabase.org",
    "publons.com",
    "openreview.net",
    "f1000research.com",
    "scite.ai",
    "researchgate.net",
    "x.com",
    "twitter.com",
    "reddit.com",
    "facebook.com",
)
_DOCUMENTS = {".pdf", ".docx", ".md", ".rst", ".tex"}
_LISTING = re.compile(r'<a href="([^"?/][^"/]*)">[^<]*</a>\s+\S+\s+\S+\s+([\d.]+[KMG]?)\s')
_UNITS = {"K": 1 << 10, "M": 1 << 20, "G": 1 << 30}
_FETCHED = {
    "github": "GitHub",
    "zenodo": "Zenodo",
    "figshare": "Figshare",
    "osf": "OSF",
    "dataverse": "Dataverse",
    "geo": "GEO",
    "pmc": "Europe PMC",
    "web": "Web",
}
_ONLY_LISTED: dict[str, tuple[str, CitedStatus]] = {
    "dryad": ("Dryad", "acceso_restringido"),
    "synapse": ("Synapse", "acceso_restringido"),
    "dbgap": ("dbGaP", "acceso_restringido"),
    "ega": ("EGA", "acceso_restringido"),
    "kaggle": ("Kaggle", "acceso_restringido"),
    "sra": ("SRA/ENA", "no_descargado"),
    "arrayexpress": ("ArrayExpress", "no_compatible"),
    "gitlab": ("GitLab", "no_compatible"),
    "bitbucket": ("Bitbucket", "no_compatible"),
    "mendeley": ("Mendeley Data", "no_compatible"),
}
_ONLY_LISTED_NOTES = Labels(
    es={
        "dryad": "Dryad exige una cuenta para descargar archivos.",
        "synapse": "Synapse exige una cuenta y aceptar sus condiciones de uso.",
        "dbgap": "Datos de acceso controlado: requieren una solicitud aprobada.",
        "ega": "Datos de acceso controlado: requieren una solicitud aprobada.",
        "kaggle": "Kaggle exige una cuenta para descargar.",
        "sra": "Lecturas de secuenciación sin procesar: suelen ocupar decenas de GB.",
        "arrayexpress": "basis aún no descarga de ArrayExpress.",
        "gitlab": "basis aún no descarga de GitLab.",
        "bitbucket": "basis aún no descarga de Bitbucket.",
        "mendeley": "basis aún no descarga de Mendeley Data.",
    },
    en={
        "dryad": "Dryad requires an account to download files.",
        "synapse": "Synapse requires an account and acceptance of its terms of use.",
        "dbgap": "Controlled-access data: an approved request is required.",
        "ega": "Controlled-access data: an approved request is required.",
        "kaggle": "Kaggle requires an account to download.",
        "sra": "Raw sequencing reads: they usually take up tens of GB.",
        "arrayexpress": "basis does not download from ArrayExpress yet.",
        "gitlab": "basis does not download from GitLab yet.",
        "bitbucket": "basis does not download from Bitbucket yet.",
        "mendeley": "basis does not download from Mendeley Data yet.",
    },
)
_FROM_REFERENCES = {"zenodo", "figshare", "osf", "dataverse", "geo", *_ONLY_LISTED}

Resolver = Callable[[str], Awaitable[list[str]]]


class _Unavailable(Exception):
    status: CitedStatus = "no_disponible"

    def __init__(self, reason: str) -> None:
        super().__init__(reason)
        self.reason = reason


class _Restricted(_Unavailable):
    status: CitedStatus = "acceso_restringido"


class _TooBig(_Unavailable):
    status: CitedStatus = "demasiado_grande"


@dataclass(frozen=True)
class Candidate:
    kind: str
    ident: str
    reference: str
    cited_at: str


@dataclass(frozen=True)
class _Remote:
    path: str
    url: str
    size: int | None


@dataclass
class _Budget:
    bytes_left: int = PAPER_LIMIT
    files_left: int = FILES_PER_PAPER
    seen: set[str] = field(default_factory=set[str])


@dataclass
class _Tally:
    got: list[FetchedFile] = field(default_factory=list[FetchedFile])
    entries: list[Entry] = field(default_factory=list[Entry])
    copies: int = 0
    big: int = 0
    over: int = 0
    failed: int = 0
    assessments: int = 0
    other_kinds: int = 0
    reason: str = ""
    notes: list[str] = field(default_factory=list[str])


def _strip(token: str) -> str:
    while token and token[-1] in _TRAILING:
        if token[-1] == ")" and token.count("(") >= token.count(")"):
            break
        token = token[:-1]
    return token


def _tokens(text: str) -> Iterator[tuple[str, int]]:
    """Addresses and DOIs with where they start, rejoined with the next word when a line break cut them."""
    for pattern in (_URL, _DOI):
        for match in pattern.finditer(text):
            raw = match.group(0)
            token = _strip(raw)
            more = _CONTINUES.match(text, match.end())
            if more and (raw[-1] in "-_" or (raw[-1] in "/." and classify(token) is None)):
                token = _strip(raw + more.group(1))
            if token:
                yield token, match.start()


def _around(text: str, at: int) -> str:
    start = max(text.rfind(". ", 0, at), text.rfind("\n", 0, at)) + 1
    ends = [i for i in (text.find(". ", at), text.find("\n", at)) if i >= 0]
    return text[start : min(ends, default=len(text))]


def _from_doi(doi: str) -> tuple[str, str] | None:
    lower = doi.lower()
    if match := re.match(r"10\.5281/zenodo\.(\d+)", lower):
        return "zenodo", match.group(1)
    if match := re.match(r"10\.6084/m9\.figshare\.(\d+)", lower):
        return "figshare", match.group(1)
    if lower.startswith("10.5061/dryad."):
        return "dryad", lower
    if match := re.match(r"10\.17605/osf\.io/([a-z0-9]{5})\b", lower):
        return "osf", match.group(1)
    if lower.startswith("10.7910/dvn/"):
        return "dataverse", f"dataverse.harvard.edu|{doi}"
    if match := re.match(r"10\.7303/(syn\d+)", lower):
        return "synapse", match.group(1)
    return None


def _rank(name: str) -> int | None:
    lower = name.lower()
    suffix = PurePosixPath(lower).suffix
    if suffix in CODE_LANGUAGES:
        return 0
    if suffix in TABULAR or suffix in DELIMITED_TEXT:
        return 1
    if archive_suffix(lower):
        return 3
    return 2 if suffix in _DOCUMENTS else None


def classify(token: str) -> tuple[str, str] | None:
    """Which kind of resource an address or DOI points to, and its identifier there."""
    if _DOI.match(token):
        return _from_doi(token)
    url = token if "://" in token else "https://" + token
    try:
        parts = urlsplit(url)
    except ValueError:
        return None
    host = (parts.hostname or "").lower().removeprefix("www.")
    path = unquote(parts.path)
    segments = [s for s in path.split("/") if s]
    if host in ("doi.org", "dx.doi.org"):
        return _from_doi(path.lstrip("/"))
    if host == "github.com" and len(segments) >= 2 and segments[0].lower() not in _GITHUB_RESERVED:
        return "github", f"{segments[0]}/{segments[1].removesuffix('.git')}"
    if host == "zenodo.org" and len(segments) >= 2:
        if segments[0] in ("record", "records") and segments[1].isdigit():
            return "zenodo", segments[1]
        if segments[0] == "doi":
            return _from_doi("/".join(segments[1:]))
    if host.endswith("figshare.com") and "articles" in segments:
        number = next((s for s in segments if s.isdigit() and len(s) >= 5), None)
        return ("figshare", number) if number else None
    if host == "osf.io" and segments and re.fullmatch(r"[a-z0-9]{5}", segments[0].lower()):
        return "osf", segments[0].lower()
    if host == "datadryad.org":
        match = re.search(r"10\.5061/dryad\.[a-z0-9.]+[a-z0-9]", path.lower())
        return "dryad", match.group(0) if match else path.lower()
    if match := re.search(r"persistentId=doi:([^&#]+)", parts.query, re.I):
        return "dataverse", f"{host}|{unquote(match.group(1))}"
    if host.endswith("ncbi.nlm.nih.gov") and (match := re.search(r"\bGSE\d+\b", parts.query)):
        return "geo", match.group(0)
    if host.endswith("synapse.org") and (match := re.search(r"syn\d+", url)):
        return "synapse", match.group(0)
    if "dbgap" in host or (host.endswith("ncbi.nlm.nih.gov") and "gap" in segments):
        match = re.search(r"phs\d{6}(?:\.v\d+\.p\d+)?", url)
        return "dbgap", match.group(0) if match else path
    if host.endswith("ega-archive.org"):
        match = re.search(r"EGA[SD]\d{11}", url)
        return "ega", match.group(0) if match else path
    for name, kind in (("kaggle.com", "kaggle"), ("gitlab.com", "gitlab"), ("bitbucket.org", "bitbucket")):
        if host == name and len(segments) >= 2:
            return kind, "/".join(segments[:2]).lower()
    if host == "data.mendeley.com":
        return "mendeley", path
    if host.endswith("ncbi.nlm.nih.gov") and (match := re.search(r"\bPMC\d{5,9}\b", path)):
        return "pmc", match.group(0)
    if segments and _rank(segments[-1]) is not None and parts.scheme in ("http", "https", ""):
        return "web", "https://" + url.split("://", 1)[1]
    return None


def _texts(folder: PaperFolder) -> Iterator[tuple[str, str, bool, str]]:
    """Text to scan, most trustworthy first: README, the paper, its supplements, then reference lists.

    Each comes with the heading it sits under."""
    if folder.readme.strip():
        yield folder.readme, "README", False, ""
    documents = sorted(folder.documents, key=lambda d: d.role is not DocRole.PAPER)
    for doc in documents:
        heading = ""
        for block in doc.blocks:
            if block.kind is BlockKind.HEADING:
                heading = block.text
            if block.kind not in (BlockKind.REFERENCE, BlockKind.FURNITURE):
                yield block.text, block.id, False, heading
    for doc in documents:
        for block in doc.blocks:
            if block.kind is BlockKind.REFERENCE:
                yield block.text, block.id, True, ""


def find_cited(folder: PaperFolder) -> list[Candidate]:
    """Every dataset, repository or supplement the folder points to, once each, in order of trust.

    Supplements in PubMed Central are fetched only for the paper itself: the README links it first, or the
    paper prints its own PMCID near the top. Direct links are taken only for data, code and archives.
    Outside the README, code repositories and direct links count only where the text says something is
    available or deposited there, so that tools the authors merely used are not taken for their code.
    """
    found: dict[tuple[str, str], Candidate] = {}

    def keep(kind: str, ident: str, reference: str, where: str) -> None:
        if kind == "pmc" and any(c.kind == "pmc" for c in found.values()):
            return
        found.setdefault((kind, ident.lower()), Candidate(kind, ident, reference, where))

    for text, where, reference_list, heading in _texts(folder):
        for token, at in _tokens(text):
            hit = classify(token)
            if hit is None or (reference_list and hit[0] not in _FROM_REFERENCES):
                continue
            if (hit[0] == "pmc" and where != "README") or (hit[0] == "web" and _rank(hit[1]) == 2):
                continue
            stated = where == "README" or _AVAILABLE.search(f"{heading}\n{_around(text, at)}")
            if hit[0] in _CODE_KINDS and not stated:
                continue
            keep(*hit, token, where)
        for pattern, kind in _ACCESSIONS:
            for match in pattern.finditer(text):
                keep(kind, match.group(0), match.group(0), where)
    paper = next((d for d in folder.documents if d.role is DocRole.PAPER), None)
    for block in paper.blocks if paper else []:
        if block.page <= 2 and block.kind is not BlockKind.REFERENCE and (match := _PMCID.search(block.text)):
            keep("pmc", match.group(1), match.group(1), block.id)
    return list(found.values())


def file_size(size: int) -> str:
    if size < 1_000_000:
        return f"{max(1, round(size / 1000))} kB"
    return (
        t(f"{size / 1e6:.1f}".replace(".", ",").removesuffix(",0"), f"{size / 1e6:.1f}".removesuffix(".0"))
        + " MB"
    )


def _count(n: int, one: str, many: str) -> str:
    return f"{n} {one if n == 1 else many}"


def _slug(candidate: Candidate) -> str:
    ident = candidate.ident
    if candidate.kind == "web":
        host = urlsplit(ident).hostname or "web"
        ident = f"{host}-{hashlib.sha256(ident.encode()).hexdigest()[:6]}"
    elif candidate.kind == "dataverse":
        ident = ident.split("|", 1)[1]
    return re.sub(r"[^\w.-]+", "-", f"{candidate.kind}-{ident}").strip("-")


def _size(text: str) -> int:
    unit = _UNITS.get(text[-1], 1)
    return int(float(text.rstrip("KMG")) * unit)


async def _public(host: str) -> list[str]:
    infos = await asyncio.get_running_loop().getaddrinfo(host, 443, type=socket.SOCK_STREAM)
    return [str(info[4][0]) for info in infos]


class Fetcher:
    """Downloads what papers cite, within size, count and time limits, into a cache shared by every run."""

    def __init__(
        self,
        cache: Path,
        recorded: dict[str, list[CitedResource]] | None = None,
        transport: httpx2.AsyncBaseTransport | None = None,
        resolve: Resolver = _public,
    ) -> None:
        self.cache = cache
        self.recorded = recorded
        self._transport = transport
        self._resolve = resolve
        self._hosts: dict[str, bool] = {}
        self._slots = asyncio.Semaphore(_PARALLEL)
        self._writing: dict[Path, asyncio.Lock] = {}
        self._client: httpx2.AsyncClient | None = None

    async def __aenter__(self) -> "Fetcher":
        self._client = httpx2.AsyncClient(
            headers={"User-Agent": f"basis/{__version__} (scientific paper review)"},
            timeout=httpx2.Timeout(30.0, connect=10.0),
            limits=httpx2.Limits(max_connections=_PARALLEL * 2),
            transport=self._transport,
        )
        return self

    async def __aexit__(
        self, kind: type[BaseException] | None, error: BaseException | None, trace: TracebackType | None
    ) -> None:
        if self._client:
            await self._client.aclose()
            self._client = None

    async def collect(self, folder: PaperFolder) -> tuple[list[CitedResource], list[Entry]]:
        """The cited resources with what became of each, and the downloaded files as folder entries."""
        if self.recorded is not None:
            resources, entries, _ = await self.restore(self.recorded.get(folder.paper_id, []))
            return resources, entries
        candidates = find_cited(folder)
        if not candidates:
            return [], []
        budget = _Budget(seen=await asyncio.to_thread(folder_hashes, folder))
        deadline = asyncio.get_running_loop().time() + SECONDS_PER_PAPER
        resources: list[CitedResource] = []
        entries: list[Entry] = []
        fetched = repositories = 0
        listed: dict[str, int] = {}
        for candidate in candidates:
            listed[candidate.kind] = listed.get(candidate.kind, 0) + 1
            if len(resources) >= _LISTED or listed[candidate.kind] > _LISTED_PER_KIND:
                continue
            if candidate.kind in _ONLY_LISTED:
                source, status = _ONLY_LISTED[candidate.kind]
                resources.append(_resource(candidate, source, status, _ONLY_LISTED_NOTES[candidate.kind]))
                continue
            source = _FETCHED[candidate.kind]
            if candidate.kind == "web":
                source = urlsplit(candidate.ident).hostname or source
            repositories += candidate.kind == "github"
            fetched += 1
            left = deadline - asyncio.get_running_loop().time()
            if fetched > _FETCHED_PER_PAPER or repositories > _REPOSITORIES_PER_PAPER:
                note = t(
                    "Se alcanzó el límite de recursos que basis descarga por artículo.",
                    "The limit on the resources basis downloads per paper was reached.",
                )
                resources.append(_resource(candidate, source, "no_descargado", note))
            elif left <= 0 or budget.bytes_left <= 0 or budget.files_left <= 0:
                limit = t("tiempo", "time") if left <= 0 else t("tamaño", "size")
                note = t(
                    f"Se alcanzó el límite de {limit} de descarga por artículo.",
                    f"The per-paper download {limit} limit was reached.",
                )
                resources.append(_resource(candidate, source, "no_descargado", note))
            else:
                resource, files = await self._fetch(candidate, source, budget, left)
                resources.append(resource)
                entries += files
        return resources, entries

    async def restore(
        self, resources: list[CitedResource]
    ) -> tuple[list[CitedResource], list[Entry], list[FetchedFile]]:
        """The files a recorded review used, from the cache or their pinned addresses, byte-checked, and
        those that could not be got back as they were."""
        entries: list[Entry] = []
        bytes_left = PAPER_LIMIT
        try:
            async with asyncio.timeout(_RESTORE_SECONDS):
                for item in (item for resource in resources for item in resource.files):
                    if safe_path(item.path) is None or item.size > min(FILE_LIMIT, bytes_left):
                        continue
                    try:
                        path = await self._download(_Remote(item.path, item.url, item.size), item.size)
                    except (_Unavailable, OSError):
                        continue
                    if await asyncio.to_thread(file_sha256, path) == item.sha256:
                        entries.append((path, item.path))
                        bytes_left -= item.size
        except TimeoutError:
            pass
        got = {rel for _, rel in entries}
        missing = [item for resource in resources for item in resource.files if item.path not in got]
        return resources, entries, missing

    async def _fetch(
        self, candidate: Candidate, source: str, budget: _Budget, seconds: float
    ) -> tuple[CitedResource, list[Entry]]:
        tally = _Tally()
        try:
            async with asyncio.timeout(seconds):
                remotes = await self._list(candidate, tally)
                await self._take(candidate, remotes, budget, tally)
        except TimeoutError:
            note = t("Se agotó el tiempo de descarga por artículo.", "The per-paper download time ran out.")
            return _resource(candidate, source, "no_descargado", note), []
        except _Unavailable as problem:
            return _resource(candidate, source, problem.status, _sentence(problem.reason)), []
        resource = _summary(candidate, source, tally)
        if candidate.kind == "pmc" and resource.status == "no_disponible":
            resource.note = t(
                "Europe PMC no ofrece para descarga los suplementos de este artículo.",
                "Europe PMC does not offer the supplements of this paper for download.",
            )
        return resource, tally.entries

    async def _list(self, candidate: Candidate, tally: _Tally) -> list[_Remote]:
        kind, ident = candidate.kind, candidate.ident
        if kind == "github":
            return await self._github(ident)
        if kind == "zenodo":
            return await self._zenodo(ident)
        if kind == "figshare":
            data = await self._json(f"https://api.figshare.com/v2/articles/{ident}")
            files = [f for f in data.get("files", []) if not f.get("is_link_only")]
            return [_Remote(str(f["name"]), str(f["download_url"]), f.get("size")) for f in files]
        if kind == "osf":
            return await self._osf(ident)
        if kind == "dataverse":
            return await self._dataverse(ident, tally)
        if kind == "geo":
            return await self._geo(ident)
        if kind == "pmc":
            url = f"https://www.ebi.ac.uk/europepmc/webservices/rest/{ident}/supplementaryFiles"
            return [_Remote(f"{ident}_suplementos.zip", url, None)]
        name = PurePosixPath(urlsplit(ident).path).name
        return [_Remote(name, ident, None)]

    async def _github(self, repository: str) -> list[_Remote]:
        api = f"https://api.github.com/repos/{repository}"
        commit = (await self._bytes(f"{api}/commits/HEAD", {"Accept": "application/vnd.github.sha"})).decode()
        if not re.fullmatch(r"[0-9a-f]{40}", commit.strip()):
            raise _Unavailable(
                t("GitHub respondió algo inesperado", "GitHub returned an unexpected response")
            )
        commit = commit.strip()
        tree = await self._json(f"{api}/git/trees/{commit}?recursive=1")
        raw = f"https://raw.githubusercontent.com/{repository}/{commit}"
        blobs = [t for t in tree.get("tree", []) if t.get("type") == "blob"]
        return [_Remote(str(t["path"]), f"{raw}/{quote(str(t['path']))}", t.get("size")) for t in blobs]

    async def _zenodo(self, record: str) -> list[_Remote]:
        data = await self._json(f"https://zenodo.org/api/records/{record}")
        if data.get("metadata", {}).get("resource_type", {}).get("subtype") == "peerreview":
            raise _Unavailable(
                t(
                    "el registro de Zenodo es una revisión por pares, que las reglas excluyen",
                    "the Zenodo record is a peer review, which the rules exclude",
                )
            )
        if data.get("metadata", {}).get("access_right", "open") != "open":
            raise _Restricted(
                t("el registro de Zenodo no es de acceso abierto", "the Zenodo record is not open access")
            )
        files = data.get("files") or []
        return [_Remote(str(f["key"]), str(f["links"]["self"]), f.get("size")) for f in files]

    async def _osf(self, node: str) -> list[_Remote]:
        queue = [f"https://api.osf.io/v2/nodes/{node}/files/osfstorage/"]
        remotes: list[_Remote] = []
        pages = 0
        while queue and pages < _OSF_PAGES:
            pages += 1
            data = await self._json(queue.pop(0))
            for item in data.get("data", []):
                attributes = item.get("attributes", {})
                if attributes.get("kind") == "folder":
                    related = (
                        item.get("relationships", {}).get("files", {}).get("links", {}).get("related", {})
                    )
                    if href := related.get("href"):
                        queue.append(str(href))
                elif download := item.get("links", {}).get("download"):
                    path = str(attributes.get("materialized_path") or attributes.get("name", "")).lstrip("/")
                    remotes.append(_Remote(path, str(download), attributes.get("size")))
            if more := data.get("links", {}).get("next"):
                queue.append(str(more))
        return remotes

    async def _dataverse(self, ident: str, tally: _Tally) -> list[_Remote]:
        host, doi = ident.split("|", 1)
        url = f"https://{host}/api/datasets/:persistentId/?persistentId=doi:{quote(doi, safe='/.')}"
        data = await self._json(url)
        remotes: list[_Remote] = []
        restricted = 0
        for item in data.get("data", {}).get("latestVersion", {}).get("files", []):
            datafile = item.get("dataFile", {})
            if item.get("restricted") or datafile.get("restricted"):
                restricted += 1
                continue
            original = datafile.get("originalFileName")
            name = str(original or datafile.get("filename") or datafile.get("id"))
            path = f"{item['directoryLabel']}/{name}" if item.get("directoryLabel") else name
            link = f"https://{host}/api/access/datafile/{datafile['id']}" + (
                "?format=original" if original else ""
            )
            size = datafile.get("originalFileSize") if original else datafile.get("filesize")
            remotes.append(_Remote(path, link, size))
        if restricted and not remotes:
            raise _Restricted(
                t(
                    "los archivos del conjunto de datos son de acceso restringido",
                    "the files of the dataset have restricted access",
                )
            )
        if restricted:
            tally.notes.append(
                _count(
                    restricted,
                    t("archivo es de acceso restringido", "file has restricted access"),
                    t("archivos son de acceso restringido", "files have restricted access"),
                )
            )
        return remotes

    async def _geo(self, series: str) -> list[_Remote]:
        base = f"https://ftp.ncbi.nlm.nih.gov/geo/series/{series[:-3]}nnn/{series}"
        remotes: list[_Remote] = []
        for folder in ("matrix", "suppl"):
            try:
                listing = (await self._bytes(f"{base}/{folder}/")).decode("utf-8", "replace")
            except _Unavailable:
                continue
            for name, size in _LISTING.findall(listing):
                remotes.append(_Remote(f"{folder}/{name}", f"{base}/{folder}/{name}", _size(size)))
        if not remotes:
            raise _Unavailable(
                t(
                    "la serie no existe en GEO o no tiene archivos públicos",
                    "the series does not exist in GEO or has no public files",
                )
            )
        return remotes

    async def _take(
        self, candidate: Candidate, remotes: list[_Remote], budget: _Budget, tally: _Tally
    ) -> None:
        chosen: list[_Remote] = []
        ranked: list[tuple[int, int, _Remote]] = []
        for remote in remotes:
            rank = _rank(remote.path)
            name = urlsplit(remote.url).path if candidate.kind == "web" else remote.path
            if safe_path(remote.path) is None or rank is None:
                tally.other_kinds += 1
            elif assessment_name(name, document=rank == 2):
                tally.assessments += 1
            elif remote.size is not None and remote.size > FILE_LIMIT:
                tally.big += 1
            else:
                ranked.append((rank, remote.size if remote.size is not None else FILE_LIMIT, remote))
        for _, size, remote in sorted(ranked, key=lambda r: (r[0], r[1])):
            if size > budget.bytes_left or budget.files_left <= 0:
                tally.over += 1
                continue
            budget.bytes_left -= size
            budget.files_left -= 1
            chosen.append(remote)
        slug = _slug(candidate)
        results = await asyncio.gather(
            *(self._download(r, _ceiling(r.size)) for r in chosen), return_exceptions=True
        )
        for remote, result in zip(chosen, results, strict=True):
            reserved = remote.size if remote.size is not None else FILE_LIMIT
            if isinstance(result, BaseException):
                budget.bytes_left += reserved
                budget.files_left += 1
                if isinstance(result, _TooBig) and remote.size is None:
                    tally.big += 1
                elif isinstance(result, _TooBig):
                    tally.failed += 1
                    tally.reason = tally.reason or t(
                        "ocupaba más de lo que declaró la fuente", "it was larger than the source declared"
                    )
                elif isinstance(result, _Unavailable | OSError):
                    tally.failed += 1
                    tally.reason = tally.reason or getattr(result, "reason", "")
                else:
                    raise result
                continue
            size = result.stat().st_size
            budget.bytes_left += reserved - size
            digest = await asyncio.to_thread(file_sha256, result)
            if digest in budget.seen:
                tally.copies += 1
                budget.bytes_left += size
                budget.files_left += 1
                continue
            budget.seen.add(digest)
            rel = f"{DOWNLOADS}{slug}/{safe_path(remote.path)}"
            tally.got.append(FetchedFile(path=rel, url=remote.url, sha256=digest, size=size))
            tally.entries.append((result, rel))

    async def _download(self, remote: _Remote, limit: int) -> Path:
        name = re.sub(r"[^\w.-]+", "_", PurePosixPath(remote.path).name) or "archivo"
        target = self.cache / hashlib.sha256(remote.url.encode()).hexdigest()[:32] / name
        async with self._writing.setdefault(target, asyncio.Lock()):
            if target.is_file() and (remote.size is None or target.stat().st_size == remote.size):
                return target
            async with self._slots:
                return await self._save(remote.url, target, limit)

    async def _save(self, url: str, target: Path, limit: int) -> Path:
        """Streams one file into the cache; another run writing the same file at once does not collide."""
        response = await self._get(url)
        partial = target.with_name(f"{target.name}.{uuid.uuid4().hex[:8]}.parcial")
        try:
            _raise_for(response)
            kind = response.headers.get("content-type", "").lower()
            if kind.startswith(("text/html", "application/xml", "text/xml")):
                raise _Unavailable(
                    t(
                        "la fuente no devolvió el archivo, sino una página o un mensaje",
                        "the source returned a page or a message instead of the file",
                    )
                )
            # A compressed body declares its compressed length; what counts is the file, measured below.
            declared = (
                "" if response.headers.get("content-encoding") else response.headers.get("content-length", "")
            )
            if declared.isdigit() and int(declared) > limit:
                raise _TooBig(
                    t("supera el tamaño máximo por archivo", "it exceeds the maximum size per file")
                )
            target.parent.mkdir(parents=True, exist_ok=True)
            size = 0
            with partial.open("wb") as out:
                async for chunk in response.aiter_bytes(1 << 16):
                    size += len(chunk)
                    if size > limit:
                        raise _TooBig(
                            t("supera el tamaño máximo por archivo", "it exceeds the maximum size per file")
                        )
                    out.write(chunk)
            partial.replace(target)
        except httpx2.HTTPError as error:
            raise _Unavailable(
                t("la conexión con la fuente se cortó", "the connection to the source was cut off")
            ) from error
        finally:
            await response.aclose()
            partial.unlink(missing_ok=True)
        return target

    async def _json(self, url: str) -> dict[str, Any]:
        try:
            data = json.loads(await self._bytes(url, {"Accept": "application/json"}))
        except ValueError as error:
            raise _Unavailable(
                t("la fuente respondió algo inesperado", "the source returned an unexpected response")
            ) from error
        if not isinstance(data, dict):
            raise _Unavailable(
                t("la fuente respondió algo inesperado", "the source returned an unexpected response")
            )
        return data

    async def _bytes(self, url: str, headers: dict[str, str] | None = None) -> bytes:
        response = await self._get(url, headers)
        try:
            _raise_for(response)
            body = bytearray()
            async for chunk in response.aiter_bytes(1 << 16):
                body += chunk
                if len(body) > _API_LIMIT:
                    raise _Unavailable(
                        t(
                            "la respuesta de la fuente es demasiado grande",
                            "the response of the source is too large",
                        )
                    )
            return bytes(body)
        except httpx2.HTTPError as error:
            raise _Unavailable(
                t("la conexión con la fuente se cortó", "the connection to the source was cut off")
            ) from error
        finally:
            await response.aclose()

    async def _get(self, url: str, headers: dict[str, str] | None = None) -> httpx2.Response:
        """A GET whose redirects are followed by hand, so that every hop goes through the same checks."""
        if self._client is None:
            raise RuntimeError("Fetcher used outside its context")
        for _ in range(_REDIRECTS):
            await self._check(url)
            try:
                request = self._client.build_request("GET", url, headers=headers)
                response = await self._client.send(request, stream=True)
            except (httpx2.HTTPError, httpx2.InvalidURL) as error:
                raise _Unavailable(
                    t("no se pudo conectar con la fuente", "could not connect to the source")
                ) from error
            if not response.is_redirect:
                return response
            await response.aclose()
            try:
                url = str(response.url.join(response.headers.get("location", "")))
            except httpx2.InvalidURL as error:
                raise _Unavailable(
                    t(
                        "la fuente redirige a una dirección no válida",
                        "the source redirects to an invalid address",
                    )
                ) from error
        raise _Unavailable(t("la fuente redirige demasiadas veces", "the source redirects too many times"))

    async def _check(self, url: str) -> None:
        try:
            parts = urlsplit(url)
            host = (parts.hostname or "").lower().rstrip(".")
        except ValueError as error:
            raise _Unavailable(t("la dirección no es válida", "the address is not valid")) from error
        if parts.scheme != "https" or not host:
            raise _Unavailable(t("solo se descarga por https", "downloads are made over https only"))
        if any(host == h or host.endswith("." + h) for h in _ASSESSMENT_HOSTS):
            raise _Unavailable(
                t(
                    "es un sitio de comentarios o evaluaciones, que las reglas excluyen",
                    "it is a site of comments or assessments, which the rules exclude",
                )
            )
        if host not in self._hosts:
            try:
                addresses = await self._resolve(host)
            except OSError as error:
                raise _Unavailable(t("no se encontró el servidor", "the server was not found")) from error
            self._hosts[host] = bool(addresses) and all(_global(a) for a in addresses)
        if not self._hosts[host]:
            raise _Unavailable(
                t("la dirección apunta a una red privada", "the address points to a private network")
            )


def _ceiling(size: int | None) -> int:
    """How much of a file to accept: what its source declared, with room for listings that round sizes."""
    return FILE_LIMIT if size is None else min(FILE_LIMIT, int(size * 1.1) + 65_536)


def _global(address: str) -> bool:
    try:
        return ipaddress.ip_address(address).is_global
    except ValueError:
        return False


def _raise_for(response: httpx2.Response) -> None:
    status = response.status_code
    if status == 200:
        return
    if status in (401, 403):
        if response.headers.get("x-ratelimit-remaining") == "0":
            raise _Unavailable(
                t(
                    "se agotaron las consultas anónimas a GitHub; vuelve a intentarlo en una hora",
                    "the anonymous queries to GitHub are used up; try again in an hour",
                )
            )
        raise _Restricted(t("la fuente exige permiso de acceso", "the source requires access permission"))
    if status in (404, 410):
        raise _Unavailable(t("no existe o no es público", "it does not exist or is not public"))
    if status == 429:
        raise _Unavailable(
            t(
                "la fuente pidió esperar antes de seguir descargando",
                "the source asked to wait before downloading more",
            )
        )
    raise _Unavailable(
        t(
            f"la fuente respondió con un error (HTTP {status})",
            f"the source responded with an error (HTTP {status})",
        )
    )


def _sentence(reason: str) -> str:
    return reason[:1].upper() + reason[1:] + "."


def _resource(candidate: Candidate, source: str, status: CitedStatus, note: str) -> CitedResource:
    return CitedResource(
        source=source, reference=candidate.reference, cited_at=candidate.cited_at, status=status, note=note
    )


def _summary(candidate: Candidate, source: str, tally: _Tally) -> CitedResource:
    size = sum(f.size for f in tally.got)
    parts = (
        [f"{_count(len(tally.got), t('archivo', 'file'), t('archivos', 'files'))}, {file_size(size)}"]
        if tally.got
        else []
    )
    file_limit, paper_limit = file_size(FILE_LIMIT), file_size(PAPER_LIMIT)
    because = f" ({tally.reason})" if tally.reason else ""
    counts = (
        (
            tally.copies,
            t("ya estaba en la carpeta", "was already in the folder"),
            t("ya estaban en la carpeta", "were already in the folder"),
        ),
        (
            tally.big,
            t(f"superaba {file_limit}", f"exceeded {file_limit}"),
            t(f"superaban {file_limit}", f"exceeded {file_limit}"),
        ),
        (
            tally.over,
            t(f"no cupo en el límite de {paper_limit}", f"did not fit within the {paper_limit} limit"),
            t(f"no cupieron en el límite de {paper_limit}", f"did not fit within the {paper_limit} limit"),
        ),
        (
            tally.failed,
            t(f"no se pudo descargar{because}", f"could not be downloaded{because}"),
            t(f"no se pudieron descargar{because}", f"could not be downloaded{because}"),
        ),
        (
            tally.assessments,
            t(
                "archivo se omitió por si era una evaluación o corrección de terceros",
                "file was skipped in case it was a third-party assessment or correction",
            ),
            t(
                "archivos se omitieron por si eran evaluaciones o correcciones de terceros",
                "files were skipped in case they were third-party assessments or corrections",
            ),
        ),
        (
            tally.other_kinds,
            t("archivo de otro tipo no se descargó", "file of another type was not downloaded"),
            t("archivos de otro tipo no se descargaron", "files of other types were not downloaded"),
        ),
    )
    parts += [_count(n, one, many) for n, one, many in counts if n]
    parts += tally.notes
    status: CitedStatus
    if tally.got:
        status = "obtenido"
    elif tally.copies and not (tally.big or tally.over or tally.failed):
        status = "ya_en_la_carpeta"
    elif tally.big:
        status = "demasiado_grande"
    elif tally.over:
        status = "no_descargado"
    else:
        status = "no_disponible"
        if not parts:
            parts.append(
                t(
                    "no contiene datos, código ni documentos que basis pueda leer",
                    "it contains no data, code or documents that basis can read",
                )
            )
    note = "; ".join(parts)
    resource = _resource(candidate, source, status, _sentence(note) if note else "")
    resource.files = tally.got
    return resource


def recorded_resources(path: Path) -> dict[str, list[CitedResource]]:
    """The resources a recorded review used, per paper, so a repetition reads exactly the same files."""
    try:
        data = json.loads(path.read_text(encoding="utf-8"))
        saved = data.get("recursos", {})
        return {paper: [CitedResource.model_validate(r) for r in items] for paper, items in saved.items()}
    except (OSError, ValueError, AttributeError):
        return {}
