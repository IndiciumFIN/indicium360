"""Browser integration on synthetic fixtures only. Does not run Excel."""
import json
import tempfile
from pathlib import Path
import sys
from playwright.sync_api import sync_playwright, expect
sys.path.insert(0,'tools')
from verify_session import verify
from catalog import ROOT

with tempfile.TemporaryDirectory() as tmp, sync_playwright() as api:
    folder=Path(tmp)
    browser=api.chromium.launch(channel='chrome',headless=True)
    page=browser.new_page(accept_downloads=True)
    page.set_default_timeout(6000)
    errors=[]
    page.on('pageerror',lambda err: errors.append(str(err)))
    url=(ROOT/'dist/bench.html').as_uri()
    page.goto(url)
    expect(page.locator('#batch option')).to_have_count(6)
    page.fill('#who','QA-SIM')
    page.fill('#build','SYNTHETIC')
    for idx in range(6):
        page.select_option('#batch',index=idx)
        page.select_option('#result','BLOQUEADO')
        page.fill('#note','Simulação de anexos. Excel não executado.')
        fixture=folder/f'synthetic-{idx}.txt'
        fixture.write_text(f'EFX synthetic {idx}')
        page.set_input_files('#file',fixture)
        page.click('#save')
        expect(page.locator('#state')).to_contain_text('Guarde o anexo')
        expect(page.locator('#save')).to_be_disabled()
        page.click('#next')
        expect(page.locator('#save')).to_be_enabled()
    with page.expect_download() as export:
        page.click('#export')
    session=folder/'session.json'
    export.value.save_as(session)
    rows=json.loads(session.read_text())
    assert len(rows)==6
    for idx,row in enumerate(rows):
        target=row['Arquivo evidência']
        assert target==row['Caso ID']+'.txt'
        (folder/f'synthetic-{idx}.txt').rename(folder/target)
    assert verify(session,folder)==6
    page.reload()
    page.set_input_files('#restore',session)
    expect(page.locator('#restored')).to_contain_text('6 registro(s)')
    expect(page.locator('#save')).to_be_disabled()
    page.set_input_files('#restore',session)
    expect(page.locator('#restored')).to_contain_text('recusada')
    expect(page.locator('#progress')).to_contain_text('6 de 346')
    page.goto(url+'?test=atomic')
    rows[-1]['SHA256']='invalid'
    session.write_text(json.dumps(rows))
    page.set_input_files('#restore',session)
    expect(page.locator('#restored')).to_contain_text('recusada')
    expect(page.locator('#progress')).to_contain_text('0 de 346')
    assert not errors,errors
    browser.close()
print('PASS Chrome: 6 synthetic sessions in one batch, export, SHA-256, restore, duplicate and invalid records')
