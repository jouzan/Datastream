"""Refresh the Markdown guides embedded in the standalone training page."""
import json
import re
from pathlib import Path

def main():
    root=Path(__file__).resolve().parents[1]
    guides={name:(root/'docs'/f'{name}.md').read_text() for name in ('bookstore','energy','trucking')}
    payload=json.dumps(guides,ensure_ascii=False).replace('<','\\u003c').replace('>','\\u003e').replace('&','\\u0026')
    page=root/'index.html'
    source=page.read_text()
    updated,count=re.subn(r'(<script id="embedded-guides" type="application/json">).*?(</script>)',lambda match:match[1]+payload+match[2],source,flags=re.S)
    if count!=1:raise ValueError('Expected exactly one embedded-guides script block')
    page.write_text(updated)
    print('Embedded all three Markdown guides in index.html')

if __name__=='__main__':main()
