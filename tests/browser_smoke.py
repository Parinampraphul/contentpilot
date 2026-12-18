"""Desktop/mobile owner journey against local PostgreSQL and built frontend."""
import os
import subprocess
import sys
import time
import uuid
from pathlib import Path
import httpx
from dotenv import load_dotenv
from playwright.sync_api import sync_playwright,expect

load_dotenv()
base='http://127.0.0.1:18227'

def start():
    p=subprocess.Popen([sys.executable,'-m','uvicorn','backend.main:app','--port','18227'],stdout=subprocess.DEVNULL,stderr=subprocess.DEVNULL)
    for _ in range(100):
        try:
            if httpx.get(base+'/api/v1/ready',timeout=.5,trust_env=False).is_success:return p
        except httpx.HTTPError:pass
        time.sleep(.2)
    p.terminate()
    raise RuntimeError('Application startup failed')

def main():
    server=start()
    try:
        with sync_playwright() as pw:
            browser=pw.chromium.launch(executable_path=os.getenv('CHROMIUM_PATH','/usr/bin/chromium'),args=['--no-sandbox','--disable-dev-shm-usage'])
            for width in (1366,390):
                page=browser.new_page(viewport={'width':width,'height':850})
                page.goto(base)
                page.get_by_label('Owner password').fill(os.environ['OWNER_PASSWORD'])
                page.get_by_role('button',name='Sign in').click()
                title='QA browser '+uuid.uuid4().hex[:10]
                page.get_by_label('Idea title').fill(title)
                page.get_by_role('button',name='Start writing').click()
                page.get_by_label('Your draft').fill('A locally verified manual draft.')
                expect(page.get_by_role('button',name='Approve this version')).to_be_enabled()
                page.get_by_role('button',name='Approve this version').click()
                expect(page.get_by_role('button',name='Copy post')).to_be_visible()
                path=page.url
                server.terminate();server.wait();server=start()
                page.goto(path)
                expect(page.get_by_label('Your draft')).to_have_value('A locally verified manual draft.')
                page.on('dialog',lambda dialog:dialog.accept())
                page.get_by_role('button',name='Mark as published').click()
                expect(page.get_by_label('Your draft')).to_be_disabled()
                page.get_by_role('link',name='Library',exact=True).click()
                page.get_by_label('Search').fill(title)
                expect(page.get_by_role('heading',name=title)).to_be_visible()
                assert page.evaluate('document.documentElement.scrollWidth <= innerWidth')
                page.close()
                print(f'Passed browser workflow at {width}px, including server restart.')
            browser.close()
    finally:
        server.terminate();server.wait()

if __name__=='__main__':main()
