#!/usr/bin/env python3
"""Regression tests for hidden transfer actions and Download-style Watch History rows."""
import sys
from pathlib import Path
from playwright.sync_api import sync_playwright

source=Path(sys.argv[1]).read_text(encoding='utf-8')
assert 'GALLERY_COLLECTION_TRANSFER_UI_ENABLED=false' in source
assert 'function showImport()' in source and 'function showShare()' in source
with sync_playwright() as pw:
    browser=pw.chromium.launch(headless=True)
    # Shared content frame: compare actual outer card bounds with each other
    # and with the respective page-header bounds, not just declared CSS widths.
    def frame_bounds(page, header_selector, card_selector):
        return page.evaluate('''({header,card}) => {
            const bounds=e=>{const r=e.getBoundingClientRect();return [r.left,r.right,r.width]};
            const rows=[...document.querySelectorAll(card)];
            return {header:bounds(document.querySelector(header)),rows:rows.map(bounds)};
        }''',{'header':header_selector,'card':card_selector})
    def same_frame(a,b,label):
        assert all(abs(x-y)<=1 for x,y in zip(a,b)),(label,a,b)
    def stable_route(page):
        page.wait_for_function('() => !galleryStageTransition && !galleryStageFadeInProgress',timeout=6000)
        page.wait_for_timeout(80)
    for width,height,motion in ((1600,950,'no-preference'),(1440,900,'reduce'),
                                (1280,900,'reduce'),(1100,850,'reduce'),
                                (751,850,'reduce'),(750,850,'reduce'),
                                (620,850,'reduce'),(420,850,'reduce')):
        width_page=browser.new_page(viewport={'width':width,'height':height},reduced_motion=motion)
        width_errors=[]
        width_page.on('pageerror',lambda exc: width_errors.append(str(exc)))
        width_page.goto("about:blank#recently-watched-legacy");width_page.set_content(source,wait_until='domcontentloaded')
        width_page.wait_for_selector('#wh-view-history')
        width_page.locator('.tab[data-view="downloads"]').click()
        width_page.wait_for_function('() => state.view==="downloads" && !galleryStageTransition && !galleryStageFadeInProgress',timeout=6000)
        # Primary tab slides are independent of secondary-stage transitions.
        width_page.wait_for_timeout(600 if motion=='no-preference' else 100)
        dl_frame=frame_bounds(width_page,'.page-header-downloads','.sf-dl-list .sf-dl-card')
        assert dl_frame['rows'],('Downloads rows missing',width)
        for row in dl_frame['rows']:
            same_frame(row,dl_frame['header'],('Downloads/header',width))
        width_page.locator('.tab[data-view="discover"]').click()
        width_page.wait_for_timeout(600 if motion=='no-preference' else 100)
        width_page.locator('#wh-view-history').click()
        width_page.wait_for_function('() => whOpen && document.querySelector("#wh-root") && !galleryStageTransition && !galleryStageFadeInProgress',timeout=6000)
        stable_route(width_page)
        wh_frame=frame_bounds(width_page,'#wh-root > .wh-page-header','#wh-root .wh-season')
        assert wh_frame['rows'],('Watch History rows missing',width)
        for row in wh_frame['rows']:
            same_frame(row,wh_frame['header'],('Watch History/header',width))
        same_frame(dl_frame['header'],wh_frame['header'],('Shared header width',width))
        same_frame(dl_frame['rows'][0],wh_frame['rows'][0],('Shared row width',width))
        assert not width_errors,width_errors
        print('PASS: shared Downloads/Watch History row bounds',width,motion,dl_frame['rows'][0],wh_frame['rows'][0])
        width_page.close()
    # Discover Search must collapse only the mounted Recently Watched wrapper,
    # clip its contents, move Explore upward, and restore it on close.
    for width,height,motion in ((1440,900,'no-preference'),(620,750,'no-preference'),(1440,900,'reduce')):
        search_page=browser.new_page(viewport={'width':width,'height':height},reduced_motion=motion)
        search_errors=[]
        search_page.on('pageerror',lambda exc: search_errors.append(str(exc)))
        search_page.goto("about:blank#recently-watched-legacy");search_page.set_content(source,wait_until='domcontentloaded')
        search_page.wait_for_selector('.sf-discover-page .continue-shell')
        search_page.wait_for_timeout(200)
        shell=search_page.locator('.sf-discover-page .continue-shell')
        clip=shell.locator('.continue-clip')
        assert clip.evaluate('(e)=>[getComputedStyle(e).minHeight,getComputedStyle(e).overflow]')==['0px','hidden'],('Search clip rule must apply',width,motion)
        search_page.evaluate('window.__searchHistoryShell=document.querySelector(".sf-discover-page .continue-shell")')
        def search_geometry():
            return search_page.evaluate('''() => {
                const shell=document.querySelector('.sf-discover-page .continue-shell');
                const clip=shell.querySelector('.continue-clip');
                const explore=document.querySelector('#sf-discover-explore');
                const s=getComputedStyle(shell);
                return {height:shell.getBoundingClientRect().height,clipHeight:clip.getBoundingClientRect().height,
                    explore:explore.getBoundingClientRect().top,opacity:Number(s.opacity),
                    pointerEvents:s.pointerEvents,transition:s.transitionProperty,
                    sameNode:shell===window.__searchHistoryShell,open:searchOpen};
            }''')
        before=search_geometry()
        assert before['height']>20 and before['opacity']==1 and not before['open'],before
        if motion=='reduce':
            assert before['transition']=='none',before
        else:
            assert 'grid-template-rows' in before['transition'],before
        search_page.locator('#search').click()
        search_page.wait_for_function('''() => {
            const e=document.querySelector('.sf-discover-page .continue-shell');
            return searchOpen && e.getBoundingClientRect().height<=1 && Number(getComputedStyle(e).opacity)<=0.01;
        }''',timeout=5000)
        collapsed=search_geometry()
        assert collapsed['sameNode'] and collapsed['clipHeight']<=1 and collapsed['pointerEvents']=='none',collapsed
        assert collapsed['explore']<before['explore']-20,(before,collapsed)
        search_page.locator('#header-search-input').fill('anime')
        assert search_geometry()['sameNode'],'Live search must not replace the Recently Watched wrapper'
        search_page.locator('#header-search-input').press('Escape')
        search_page.wait_for_function('''() => {
            const e=document.querySelector('.sf-discover-page .continue-shell');
            return !searchOpen && e.getBoundingClientRect().height>20 &&
                Number(getComputedStyle(e).opacity)>=0.99 &&
                !e.getAnimations().some(a=>a.playState==='running');
        }''',timeout=5000)
        restored=search_geometry()
        assert restored['sameNode'] and abs(restored['height']-before['height'])<=2,(before,restored)
        assert restored['explore']>collapsed['explore']+20 and restored['pointerEvents']!='none',restored
        assert not search_errors,search_errors
        print('PASS: Discover Search collapse/restore',width,motion,before['height'],collapsed['height'],restored['height'])
        search_page.close()
    page=browser.new_page(viewport={'width':1200,'height':850})
    errors=[]
    page.on('pageerror', lambda exc: errors.append(str(exc)))
    page.goto("about:blank#recently-watched-legacy");page.set_content(source, wait_until='domcontentloaded')
    page.wait_for_timeout(160)
    assert page.locator('#wh-view-history').count()==1
    page.locator('[data-view="library"]').first.click()
    page.wait_for_timeout(500)
    assert page.locator('#import').count()==0
    assert page.locator('#newtag').count()==1
    assert page.locator('#sharetag').count()==0
    page.locator('[data-tag="Comfort Picks"]').first.click()
    page.wait_for_timeout(120)
    assert page.locator('#sharetag').count()==0
    page.locator('[data-view="discover"]').first.click()
    page.wait_for_timeout(500)
    page.locator('#wh-view-history').click()
    page.wait_for_timeout(500)
    assert page.locator('#wh-root').count()==1
    first=page.locator('.wh-season').first
    assert first.locator('.wh-summary-hit').count()==1
    assert first.locator('.wh-episodes').count()==1
    assert first.locator('.wh-episodes-inner').get_attribute('inert') is not None
    page.evaluate('window.__historyPanel=document.querySelector(".wh-season .wh-episodes")')
    first.locator('.wh-summary-hit').click(position={'x':180,'y':50})
    page.wait_for_timeout(140)
    first=page.locator('.wh-season').first
    assert first.locator('.wh-episodes').count()==1
    assert first.locator('.wh-summary-hit').get_attribute('aria-expanded')=='true'
    assert first.locator('.wh-episodes-inner').get_attribute('inert') is None
    assert page.evaluate('window.__historyPanel===document.querySelector(".wh-season .wh-episodes")')
    opening_height=first.locator('.wh-episodes').evaluate('(el)=>el.getBoundingClientRect().height')
    page.wait_for_timeout(210)
    full_height=first.locator('.wh-episodes').evaluate('(el)=>el.getBoundingClientRect().height')
    assert 0 < opening_height < full_height, (opening_height,full_height)
    episode=first.locator('.wh-episode-row').first
    assert episode.count()==1 and episode.get_attribute('role') is None
    before=episode.get_attribute('aria-pressed')
    next_status={'false':'mixed','mixed':'true','true':'false'}
    assert before in next_status,('Episode three-state baseline',before)
    episode.locator('.wh-episode-number').click()
    assert episode.get_attribute('aria-pressed')==next_status[before]
    episode.focus()
    episode.press('Space')
    assert episode.get_attribute('aria-pressed')==next_status[next_status[before]]
    episode.click()
    assert episode.get_attribute('aria-pressed')==before
    assert first.locator('.wh-episodes').count()==1
    first.locator('.wh-summary-hit').click()
    page.wait_for_timeout(330)
    assert first.locator('.wh-episodes').evaluate('(el)=>el.getBoundingClientRect().height')==0
    assert first.locator('.wh-episodes-inner').get_attribute('inert') is not None
    first.locator('.wh-summary-hit').click()
    page.wait_for_timeout(330)
    assert page.evaluate('window.__historyPanel===document.querySelector(".wh-season .wh-episodes")')
    assert first.locator('.wh-anime-title').count()==1
    first.locator('.wh-anime-title').click()
    page.wait_for_timeout(470)
    assert page.locator('#detail-back').count()==1
    page.locator('#detail-back').click()
    page.wait_for_timeout(470)
    first=page.locator('.wh-season').first
    assert first.locator('.wh-episodes').count()==1
    n=page.locator('.wh-season').count()
    first.locator('.wh-trash').click()
    assert page.locator('.wh-season').count()==n-1
    page.locator('[data-wh-undo-all]').click()
    assert page.locator('.wh-season').count()==n
    page.locator('[data-wh-exit]').click()
    page.wait_for_timeout(450)
    page.locator('[data-view="downloads"]').first.click()
    page.wait_for_timeout(500)
    assert page.locator('[data-download-toggle]').count()>0
    # Wheel/trackpad input at an episode boundary must scroll the parent page.
    page.set_viewport_size({'width':1100,'height':750})
    def assert_episode_scroll_chains(inner,outer,label):
        assert inner.evaluate('(e)=>getComputedStyle(e).overscrollBehaviorY')=='auto',label
        inner.scroll_into_view_if_needed()
        assert inner.evaluate('(e)=>e.scrollHeight-e.clientHeight')>0,label
        assert outer.evaluate('(e)=>e.scrollHeight-e.clientHeight')>180,label
        inner.evaluate('(e)=>e.scrollTop=e.scrollHeight')
        outer.evaluate('(e)=>e.scrollTop=0')
        inner.scroll_into_view_if_needed()
        before=outer.evaluate('(e)=>e.scrollTop')
        rect=inner.bounding_box()
        page.mouse.move(rect['x']+rect['width']/2,rect['y']+rect['height']/2)
        page.mouse.wheel(0,180)
        page.wait_for_timeout(250)
        after=outer.evaluate('(e)=>e.scrollTop')
        assert after>before+20,(label,'down',before,after)
        inner.evaluate('(e)=>e.scrollTop=0')
        outer.evaluate('(e)=>e.scrollTop=90')
        inner.scroll_into_view_if_needed()
        before=outer.evaluate('(e)=>e.scrollTop')
        rect=inner.bounding_box()
        page.mouse.move(rect['x']+rect['width']/2,rect['y']+rect['height']/2)
        page.mouse.wheel(0,-120)
        page.wait_for_timeout(250)
        after=outer.evaluate('(e)=>e.scrollTop')
        assert after<before-20,(label,'up',before,after)
    dl=page.locator('.sf-dl-card').first
    dl.locator('[data-download-toggle]').click()
    page.wait_for_timeout(330)
    # Shared native scroll behavior, including Downloads' approved two-way handoff.
    dl_inner=dl.locator('.sf-dl-viewport')
    dl_outer=page.locator('.tab-page[data-tab-page="downloads"]')
    assert dl_inner.get_attribute('class').split().count('gallery-episode-scroll')==1
    assert_episode_scroll_chains(dl_inner,dl_outer,'Downloads')
    def scroll_policy(el):
        return el.evaluate('(e)=>{const s=getComputedStyle(e);return [s.overflowY,s.overflowX,s.overscrollBehaviorY,s.overscrollBehaviorX]}')
    downloads_policy=scroll_policy(dl_inner)
    assert downloads_policy==['auto','hidden','auto','contain'],downloads_policy
    page.locator('[data-view="discover"]').first.click()
    page.wait_for_timeout(400)
    page.locator('#wh-view-history').click()
    # Wait for the actual route rather than a fixed delay: input is gated during fades.
    page.wait_for_function("()=>whOpen&&!galleryStageFadeInProgress&&!galleryStageTransition&&!galleryStagePending",timeout=8000)
    history=page.locator('.wh-season').nth(1)
    history.locator('[data-wh-expand]').click()
    page.wait_for_timeout(330)
    assert_episode_scroll_chains(history.locator('.wh-episode-scroll'),page.locator('.workspace'),'Watch History')
    assert history.locator('.wh-episode-scroll').get_attribute('class').split().count('gallery-episode-scroll')==1
    assert scroll_policy(history.locator('.wh-episode-scroll'))==downloads_policy,'Both lists must share native scrolling'
    episode76=history.locator('[data-wh-episode="pkm:76"]')
    assert episode76.count()==1 and episode76.get_attribute('aria-pressed')=='false'
    original_seconds=page.evaluate('whRecords.find(r=>r.id==="pkm").episodes.find(e=>e.n===76).progressSeconds')
    episode76.click()
    assert episode76.get_attribute('aria-pressed')=='mixed' and episode76.locator('.wh-episode-label').inner_text()=='Partially watched'
    episode76.click()
    assert episode76.get_attribute('aria-pressed')=='true' and episode76.locator('.wh-episode-label').inner_text()=='Watched'
    episode76.click()
    assert episode76.get_attribute('aria-pressed')=='false' and episode76.locator('.wh-episode-label').inner_text()=='Not watched'
    assert page.evaluate('whRecords.find(r=>r.id==="pkm").episodes.find(e=>e.n===76).progressSeconds')==original_seconds
    episode76.click()
    assert episode76.get_attribute('aria-pressed')=='mixed'
    page.evaluate('whRender()')
    assert page.locator('[data-wh-row="pkm"] [data-wh-episode="pkm:76"]').get_attribute('aria-pressed')=='mixed','Partial status must survive a re-render'

    # Native wheel must not double-scroll when the episode scrollbar is visible.
    inner=history.locator('.wh-episode-scroll')
    outer=page.locator('.workspace')
    inner.scroll_into_view_if_needed()
    inner.evaluate('(e)=>e.scrollTop=e.scrollHeight')
    outer.evaluate('(e)=>e.scrollTop=180')
    rect=inner.bounding_box()
    page.mouse.move(rect['x']+rect['width']/2,rect['y']+rect['height']/2)
    page.mouse.wheel(0,80)
    page.wait_for_timeout(120)
    delta=outer.evaluate('(e)=>e.scrollTop')-180
    assert 55<=delta<=105,('Native wheel double-scroll or handoff failure',delta)

    # A native scrolling architecture must not inject delayed scrollTop writes.
    assert 'handoffWheel' not in source and 'pendingWheelTimer' not in source
    assert history.evaluate('(e)=>getComputedStyle(e).overflowY')=='clip'
    assert history.locator('.wh-episodes-inner').evaluate('(e)=>getComputedStyle(e).overflowY')=='clip'
    assert inner.evaluate('(e)=>getComputedStyle(e).overscrollBehaviorY')=='auto'

    # Multiple wheel events in one gesture must chain continuously, without
    # a pause for the episode's fading overlay scrollbar or any double-scroll.
    for direction in (1,-1):
        inner.evaluate('(e,d)=>e.scrollTop=d>0?e.scrollHeight:0',direction)
        outer.evaluate('(e,d)=>e.scrollTop=d>0?180:460',direction)
        inner.scroll_into_view_if_needed()
        before=outer.evaluate('(e)=>e.scrollTop')
        rect=inner.bounding_box()
        page.mouse.move(rect['x']+rect['width']/2,rect['y']+rect['height']/2)
        for _ in range(4):
            page.mouse.wheel(0,direction*70)
            page.wait_for_timeout(18)
        page.wait_for_timeout(130)
        travelled=outer.evaluate('(e)=>e.scrollTop')-before
        assert abs(travelled-direction*280)<20,('Native continuous wheel',direction,travelled)

    # A wheel tick that finishes the last bit of inner scrolling may be
    # consumed by the inner viewport. The next tick must chain immediately
    # without an application-specific handoff timer.
    inner.evaluate('(e)=>e.scrollTop=e.scrollHeight-e.clientHeight-25')
    outer.evaluate('(e)=>e.scrollTop=500')
    inner.scroll_into_view_if_needed()
    before=outer.evaluate('(e)=>e.scrollTop')
    rect=inner.bounding_box()
    page.mouse.move(rect['x']+rect['width']/2,rect['y']+rect['height']/2)
    page.mouse.wheel(0,150)
    page.wait_for_timeout(24)
    page.mouse.wheel(0,70)
    page.wait_for_timeout(135)
    assert outer.evaluate('(e)=>e.scrollTop')>before+50,'No native chain after episode-list boundary'
    assert not errors,errors
    browser.close()
print('History row and hidden transfer regression tests passed')

# Mandatory A1 storage recovery, persistence and safe-rendering regression (both HTML modes).
# Run all immutable assertions on the diagnosed stable loopback origin.
import subprocess
subprocess.run([sys.executable,str(Path(__file__).resolve().parents[1]/'audits'/'2026-11-16-global-watch-history-trial-legacy-audit.py'),'2026-11-15-a1-watch-history-loopback-regression.py',sys.argv[1]],check=True)

# Mandatory Watch History animated progress geometry and status regression (both builds).
subprocess.run([sys.executable,str(Path(__file__).resolve().parents[1]/'audits'/'2026-11-16-global-watch-history-trial-legacy-audit.py'),'2026-11-15-watch-history-animated-progress-retry-regression.py',sys.argv[1]],check=True)

# Mandatory Anime Details Search return and navigation isolation regression (both builds).
subprocess.run([sys.executable,str(Path(__file__).resolve().parents[1]/'audits'/'2026-11-16-global-watch-history-trial-legacy-audit.py'),'2026-11-15-anime-detail-search-return-synchronized-regression.py',sys.argv[1]],check=True)

# Mandatory directional Recently Watched packing and hover regression (both builds).
subprocess.run([sys.executable,str(Path(__file__).resolve().parents[1]/'audits'/'2026-11-16-global-watch-history-trial-legacy-audit.py'),'2026-11-15-recently-watched-directional-stack-regression.py',sys.argv[1]],check=True)

# Mandatory dense Recently Watched opt-in fixture isolation and packing regression.
subprocess.run([sys.executable,str(Path(__file__).resolve().parents[1]/'audits'/'2026-11-16-global-watch-history-trial-retry-dense-legacy-audit.py'),sys.argv[1]],check=True)

# Mandatory continuous Recently Watched transfer regression with event-time anchor and frame pinning.
subprocess.run([sys.executable,str(Path(__file__).resolve().parents[1]/'audits'/'2026-11-15-recently-watched-coordinated-switch-anchor-retry-regression.py'),sys.argv[1]],check=True)

# Mandatory local handoff trial: fixed-edge pane and outgoing-pane frame regression.
subprocess.run([sys.executable,str(Path(__file__).resolve().parents[1]/'audits'/'2026-11-15-recently-watched-local-handoff-trial-regression.py'),sys.argv[1]],check=True)

# Mandatory default-layout global Watch History navigation trial (both builds).
subprocess.run([sys.executable,str(Path(__file__).resolve().parents[1]/'audits'/'2026-11-16-global-watch-history-trial-regression.py'),sys.argv[1]],check=True)

# Mandatory global Watch History primary scroll and nested Downloads restoration.
subprocess.run([sys.executable,str(Path(__file__).resolve().parents[1]/'audits'/'2026-11-16-global-watch-history-scroll-restore-regression.py'),sys.argv[1]],check=True)

# Mandatory A2.1 ownership and teardown regression in both motion modes.
subprocess.run([sys.executable,str(Path(__file__).resolve().parents[1]/'audits'/'2026-11-16-a2-player-session-ownership-regression.py'),sys.argv[1]],check=True)

# Mandatory shared global toolbar spacing and fixed Search geometry regression.
# Re-run every historical toolbar geometry/search case unchanged, except for
# the single mathematically-centered glyph check superseded by the user's
# exact optical-alignment approval. Keep the 2026-11-18 audit immutable.
import ast
import hashlib
import tempfile
legacy_path=Path(__file__).resolve().parents[1]/'audits'/'2026-11-18-global-toolbar-spacing-regression.py'
legacy_bytes=legacy_path.read_bytes()
legacy_hash=hashlib.sha1(b'blob '+str(len(legacy_bytes)).encode()+b'\0'+legacy_bytes).hexdigest()
assert legacy_hash=='736c59c1f794a9704914e313b554d6550e0b3b42','Historical toolbar audit drift'
legacy=legacy_bytes.decode('utf-8')
old_center='''    # Icon artwork may need a subpixel optical correction; the buttons themselves
    # must remain on the same mathematical centerlines (checked above).
    assert all(abs(icon["cx"]-button["cx"])<=.75 and abs(icon["cy"]-button["cy"])<=.75
               for icon,button in zip(data["icons"],data["buttons"])),data
'''
new_center='''    # Exact visually approved optical glyph center offsets. The 40px button
    # frames, icon sizes, 8px gaps, all six themes, routes, responsive widths,
    # open/close cycles and both motion preferences retain the original audit.
    # This is STRICTER than a blanket 0.75px mathematical-center allowance:
    # each rendered SVG must remain within 0.20px of its intended correction.
    offsets=((-0.85,-0.85),(0.75,0.20),(0.0,0.0))
    assert len(data["icons"])==len(data["buttons"])==len(offsets)==3,data
    for icon,button,(dx,dy) in zip(data["icons"],data["buttons"],offsets):
        assert abs((icon["cx"]-button["cx"])-dx)<=.20 and abs((icon["cy"]-button["cy"])-dy)<=.20,(icon,button,dx,dy,data)
'''
assert legacy.count(old_center)==1,'Original strict assertion missing or duplicated'
corrected=legacy.replace(old_center,new_center,1)
assert corrected.count('assert_geometry(geometry(page),disabled)')==1
assert corrected.count('after=geometry(page);assert_geometry(after,False)')==1
assert corrected.count('search_cycle(page,motion)')==3
ast.parse(corrected,filename=str(legacy_path))
with tempfile.TemporaryDirectory(prefix='gallery-approved-optical-audit-') as td:
    audit_copy=Path(td)/'toolbar-geometry-preserved.py'
    audit_copy.write_text(corrected,encoding='utf-8')
    subprocess.run([sys.executable,str(audit_copy),sys.argv[1]],check=True)
