"""Chrome, actual generated documents, offline network monitor and axe-core."""
from pathlib import Path
from playwright.sync_api import sync_playwright,expect
import sys

axe=Path(sys.argv[1]).read_text()
failures=[]
with sync_playwright() as pw:
    browser=pw.chromium.launch(channel='chrome',headless=True)
    print('Browser',browser.version)
    page=browser.new_page(reduced_motion='reduce')
    page.set_default_timeout(4500)
    page.on('request',lambda req: failures.append('network') if req.url.startswith(('https:','http:')) else None)
    page.on('pageerror',lambda e: failures.append(str(e)))
    def audit(name):
        violations=page.evaluate("""async () => (await axe.run(document,{
          runOnly:{type:'tag',values:['wcag2a','wcag2aa','wcag21a','wcag21aa']},
          resultTypes:['violations']
        })).violations.map(v=>[v.id,v.nodes.length,v.nodes[0].target])""")
        print('axe',name,violations,flush=True)
        failures.extend(violations)
    for doc in ('index','bench'):
        page.goto((Path('dist')/(doc+'.html')).resolve().as_uri())
        page.evaluate(axe+'\n;void 0')
        for width in (320,390,768,1440):
            page.set_viewport_size({'width':width,'height':900})
            sizes=page.evaluate('[document.documentElement.scrollWidth,innerWidth]')
            assert sizes[0]<=sizes[1],(doc,width,sizes)
        page.set_viewport_size({'width':390,'height':850})
        print(doc,'render ms',page.evaluate('performance.getEntriesByType("navigation")[0].loadEventEnd'))
        audit(doc)
        if doc=='index':
            page.keyboard.press('Tab')
            expect(page.locator('a.skip')).to_be_focused()
            page.keyboard.press('Tab')
            expect(page.locator('#query')).to_be_focused()
            page.keyboard.type('Ctrl+F5')
            expect(page.locator('article')).to_have_count(1)
            for _ in range(6):
                page.keyboard.press('Tab')
            expect(page.locator('summary')).to_be_focused()
            page.keyboard.press('Enter')
            expect(page.locator('details')).to_have_attribute('open','')
            page.keyboard.press('Tab')
            expect(page.locator('article a').first).to_be_focused()
            audit('detail')
            page.select_option('#product','learning')
            audit('lessons')
            page.select_option('#product','python')
            audit('python')
        else:
            page.keyboard.press('Tab')
            expect(page.locator('summary')).to_be_focused()
            page.keyboard.press('Enter')
            page.keyboard.press('Tab')
            expect(page.locator('#restore')).to_be_focused()
            page.click('#save')
            expect(page.locator('#state')).to_contain_text('Preencha')
            audit('error')
    browser.close()
assert not failures,failures
print('PASS keyboard, axe, four widths and no external requests')
