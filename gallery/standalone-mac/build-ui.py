#!/usr/bin/env python3
"""Build a disposable, native-data Gallery interface from modular source.

Never edit tracked gallery/src files or the generated release HTML. The original
builder remains authoritative for style/script ordering and artwork modes.
Every Cmd+R in the development Electron shell reruns this script.
"""
import argparse
import ast
import hashlib
import importlib.util
import shutil
import tempfile
from pathlib import Path

GALLERY = Path(__file__).resolve().parents[1]
SCRIPT = Path(__file__).resolve().parent
BUILDER = GALLERY / "tools" / "build-gallery.py"
APPEARANCE_CANDIDATE = GALLERY / "changes" / "previews" / "2026-12-06-appearance-accessibility-contrast-preview-06.py"

def git_blob(raw):
    return hashlib.sha1(b"blob " + str(len(raw)).encode() + b"\0" + raw).hexdigest()

def apply_accepted_appearance(src):
    """Rehearse pinned Rev 06 in disposable A2 source; never execute preview script."""
    tree = ast.parse(APPEARANCE_CANDIDATE.read_text(encoding="utf-8"))
    literals = {}
    for node in tree.body:
        if isinstance(node, ast.Assign) and len(node.targets) == 1 and isinstance(node.targets[0], ast.Name):
            if node.targets[0].id in ("PREVIEW_CONTRACT", "PATCHES"):
                literals[node.targets[0].id] = ast.literal_eval(node.value)
    contract = literals["PREVIEW_CONTRACT"]
    patches = literals["PATCHES"]
    if contract["preview_sha256"] != "d1b45b85f73494b036fd297c5b51a237c70ea4ca16eb33e97537f77acfefc97b":
        raise ValueError("Unapproved appearance candidate; refuse A2 rehearsal")
    expected = {
        "gallery/src/styles/28-unified-headers-and-history-frame.css",
        "gallery/src/js/19h-bootstrap.js",
    }
    if set(patches) != expected or set(contract["base_source_blobs"]) != expected:
        raise ValueError("Unexpected appearance patch paths")
    for path in sorted(expected):
        target = src / path.removeprefix("gallery/src/")
        original = target.read_bytes()
        if git_blob(original) != contract["base_source_blobs"][path]:
            raise ValueError("Canonical source drift before appearance rehearsal: " + path)
        changed = original + patches[path].encode("utf-8")
        if git_blob(changed) != contract["source_blobs"][path]:
            raise ValueError("Accepted appearance patch digest mismatch: " + path)
        target.write_bytes(changed)


def exact_replace(text, before, after):
    if text.count(before) != 1:
        raise ValueError("Gallery source anchor changed; stop rather than patch ambiguous code")
    return text.replace(before, after, 1)

def replace_file(src, rel, transformer):
    file = src / rel
    old = file.read_text(encoding="utf-8")
    new = transformer(old)
    if new == old or not new.strip():
        raise ValueError("Gallery live-data adaptation produced no change")
    file.write_text(new, encoding="utf-8")

def prepare_source(src, appearance_preview=False):
    # The canonical design preview deliberately contains fictional records.
    # All replacements happen only in a freshly copied temporary source tree.
    def empty_demo(old):
        if not old.startswith("const demo=[") or not old.rstrip().endswith("];"):
            raise ValueError("Unexpected demo data fragment")
        return "const demo=[];\n"
    replace_file(src, "js/03-data-anime-catalogue.js", empty_demo)

    # The canonical HTML is a bordered desktop preview; A2 is a native Mac
    # window. Seed the body class in the DISPOSABLE template before CSS/layout
    # can paint on first load OR Cmd+R, preventing a transient desktop frame.
    # This never touches the tracked canonical Gallery.template.html.
    replace_file(src, "Gallery.template.html",
        lambda old: exact_replace(old, '<body data-theme="ocean">',
                                  '<body class="gallery-a2-integrated-window" data-theme="ocean">'))

    def empty_history(old):
        start = old.find("const whSeed=[")
        end = old.find("\n];", start)
        if start < 0 or end < 0 or old.count("const whSeed=[") != 1:
            raise ValueError("Unexpected history seed fragment")
        return old[:start] + "const whSeed=[];" + old[end + 3:]
    replace_file(src, "js/06-data-watch-history.js", empty_history)
    replace_file(src, "js/07a-watch-history.js",
        lambda old: exact_replace(old, "let whRecords=whLoadRecords();",
                                  "let whRecords=[];"))
    replace_file(src, "js/07d-downloads-state.js",
        lambda old: exact_replace(old, "const downloadDemo={entries:makeDemoDownloadEntries(),",
                                  "const downloadDemo={entries:[],"))

    # No simulated extension, catalogue or playback source is presented as real.
    def empty_sources(old):
        if "const SOURCES_PREVIEW_CATALOG=Object.freeze([" not in old:
            raise ValueError("Unexpected provider catalogue")
        return ("const SOURCES_PREVIEW_CATALOG=Object.freeze([]);\n"
                "const SOURCES_PREVIEW_REPO=Object.freeze({id:'disabled',"
                "name:'Not connected in standalone development',publisher:'',url:''});\n")
    replace_file(src, "js/14-data-source-providers.js", empty_sources)
    replace_file(src, "js/16-data-source-listings.js",
        lambda old: "const SOURCE_PREVIEW_LISTINGS=Object.freeze({});\n"
        if "const SOURCE_PREVIEW_LISTINGS=Object.freeze({" in old else old)
    def no_discovery(old):
        start = old.find("function getSourceCataloguePreview(){")
        end = old.find("function discoverSourceCount(", start)
        if start != 0 or end < 0:
            raise ValueError("Unexpected Discover source adapter")
        safe = """function getSourceCataloguePreview(){
 return {installed:[],catalogSources:[],listings:new Map(),titles:[],duplicates:0,cached:false};
}
function sourceCatalogueEmptyMarkup(){
 return '<section class="discover-source-empty" aria-label="Discovery unavailable">'
 +'<div class="discover-source-empty-icon">'+icon('info',26)+'</div>'
 +'<h2>Discovery is not connected yet</h2>'
 +'<p>This standalone development build reads Library and Watch History from Gallery-owned storage. Streaming providers, downloads and playback are not yet available.</p></section>';
}
"""
        return safe + old[end:]
    replace_file(src, "js/17a-sources.js", no_discovery)

    # Disposable native A2 selected-file player: reuse the existing canonical
    # player page, controls and event handlers without a fictional catalogue
    # entry or edits to shipped/full/lightweight source. The only A2 route is
    # explicitly selected in the trusted Mac picker.
    def native_local_player_page(old):
        before = """ const x=demo.find(d=>d.id===state.detailId),p=state.playback,s=x&&activeInstallment(x);
 if(!x||!s||!p)return '';
 const label=s.kind==='Movie'?'Movie':`Episode ${p.episode}`;
 const prev=playbackNeighbor(-1),next=playbackNeighbor(1);
 const autoplayNext=playerCanAdvance();
 const centerPrimary=s.kind==='Movie'?installmentDisplayName(x,s):`Episode ${p.episode}`;
 const centerSecondary=s.kind?(s.kind==='Movie'?'Movie':s.kind):s.label;"""
        after = """ const p=state.playback;
 const local=Boolean(p?.galleryA2Local&&window.galleryA2LocalSelection);
 const x=local?{name:window.galleryA2LocalSelection.name}:demo.find(d=>d.id===state.detailId);
 const s=local?{kind:'Movie',label:'Local video'}:x&&activeInstallment(x);
 if(!x||!s||!p)return '';
 const label=s.kind==='Movie'?'Movie':`Episode ${p.episode}`;
 const prev=local?null:playbackNeighbor(-1),next=local?null:playbackNeighbor(1);
 const autoplayNext=local?false:playerCanAdvance();
 const centerPrimary=local?'Local video':s.kind==='Movie'?installmentDisplayName(x,s):`Episode ${p.episode}`;
 const centerSecondary=local?'Selected from your Mac':s.kind?(s.kind==='Movie'?'Movie':s.kind):s.label;"""
        return exact_replace(old,before,after)
    replace_file(src,"js/11b-player-page.js",native_local_player_page)
    # A2 never allows the canonical browser-preview file input or simulated
    # media to substitute for the one trusted native picker / loopback route.
    replace_file(src,"js/11h-player-controls.js",
        lambda old: exact_replace(old,
            " document.getElementById('open-local-video').onclick=openLocalForPlayer;",
            " document.getElementById('open-local-video').onclick=()=>showPlayerNotice('Use Cmd+O to open a local video.');"))

    # Preview-only A2 rehearsal: exact accepted appearance before the native overlay.
    # The default native build remains unchanged until native Light backing is verified.
    if appearance_preview:
        apply_accepted_appearance(src)

    # Reuse the canonical script fragment order; append the developer-only
    # renderer adapter to the LAST isolated source fragment before assembly.
    adapter = (SCRIPT / "live-adapter.js").read_text(encoding="utf-8")
    replace_file(src, "js/19h-bootstrap.js", lambda old: old + "\n" + adapter + "\n")
    css = (SCRIPT / "live-status.css").read_text(encoding="utf-8")
    replace_file(src, "styles/28-unified-headers-and-history-frame.css",
                 lambda old: old + "\n" + css + "\n")

def build(output, mode, appearance_preview=False):
    spec = importlib.util.spec_from_file_location("gallery_source_builder", BUILDER)
    builder = importlib.util.module_from_spec(spec)
    spec.loader.exec_module(builder)
    with tempfile.TemporaryDirectory(prefix="gallery-a2-source-") as work:
        source_copy = Path(work) / "src"
        shutil.copytree(GALLERY / "src", source_copy)
        prepare_source(source_copy, appearance_preview=appearance_preview)
        builder.SOURCE_DIR = source_copy
        builder.TEMPLATE = source_copy / "Gallery.template.html"
        builder.MANIFEST = source_copy / "build-manifest.json"
        result = builder.build(mode)
        if b"window.galleryStandalone.readSnapshot" not in result or b"const demo=[];" not in result:
            raise ValueError("Native Gallery renderer adaptation missing")
        output.parent.mkdir(parents=True, exist_ok=True)
        temporary_output = output.with_name(output.name + ".pending")
        temporary_output.write_bytes(result)
        temporary_output.replace(output)
        print("A2 disposable interface assembled from source", mode, len(result))

def main():
    parser = argparse.ArgumentParser(description=__doc__)
    parser.add_argument("--output", required=True, type=Path)
    parser.add_argument("--mode", choices=("development", "full"), default="full")
    parser.add_argument("--appearance-preview", action="store_true", help="Disposable accepted Rev 06 appearance rehearsal; not a native release")
    args = parser.parse_args()
    output = args.output.resolve()
    # Do not let this disposable builder overwrite either canonical deliverable.
    if output in ((GALLERY / "Gallery-current.html").resolve(),
                  (GALLERY / "Gallery-development.html").resolve()):
        raise SystemExit("Refusing to overwrite the Gallery release or preview HTML")
    build(output, args.mode, appearance_preview=args.appearance_preview)

if __name__ == "__main__":
    main()
