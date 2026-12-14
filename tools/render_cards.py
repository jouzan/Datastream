"""Build the six concise cards in the standalone page."""
import html
import json
import re
from pathlib import Path

def main():
    root=Path(__file__).resolve().parents[1]
    data=json.loads((root/'tools'/'cards.json').read_text())
    cards=[]
    for card in data['cards']:
        e=lambda key:html.escape(card[key])
        items=lambda key:''.join('<li>'+html.escape(item)+'</li>' for item in card[key])
        sources=''.join('<a href="'+html.escape(url,quote=True)+'" target="_blank" rel="noopener">'+html.escape(title)+'</a>' for title,url in card['sources'])
        question_sources=''.join('<a href="'+html.escape(url,quote=True)+'" target="_blank" rel="noopener">'+html.escape(title)+'</a>' for title,url in card['question_sources'])
        cards.append(f'''<article class="card" style="--accent:{e('accent')};--tint:{e('tint')}" id="{e('id')}">
<div class="card-head"><div class="icon" aria-hidden="true"><svg viewBox="0 0 32 32">{card['icon']}</svg></div><div><h2>{e('title')}</h2><div class="category">{e('category')}</div></div></div>
<p class="tagline">{e('tagline')}</p><p class="history">{e('history')}</p>
<section class="block"><h3>What it does</h3><p>{e('plain')}</p></section>
<section class="block company-list"><h3>Who uses it</h3><p>{card['users']}</p></section>
<div class="tradeoffs"><section class="pros"><h3>Pros</h3><ul>{items('pros')}</ul></section><section class="cons"><h3>Cons</h3><ul>{items('cons')}</ul></section></div>
<section class="discovery"><h3>Questions to uncover pain points</h3><ol>{items('questions')}</ol><div class="sources"><span>Question research:</span>{question_sources}</div></section>
<div class="sources"><span>Sources:</span>{sources}</div></article>''')
    page=root/'index.html';source=page.read_text()
    source,count=re.subn(r'(<section class="cards" aria-label=").*?(</section>\s*</main>)',lambda m:'<section class="cards" aria-label="Six technology cheatsheets">\n'+'\n'.join(cards)+'\n</section>\n</main>',source,flags=re.S)
    if count!=1:raise ValueError('Expected one technology card region')
    source,count=re.subn(r'const EXAMPLES=.*?;\nconst guides=',lambda m:'const EXAMPLES='+json.dumps(data['examples'],ensure_ascii=False).replace('<','\\u003c')+';\nconst guides=',source,flags=re.S)
    if count!=1:raise ValueError('Expected one examples object')
    source=source.replace("['postgresql','flink','spark','kafka']","['postgresql','flink','spark','kafka','redis','emr']")
    source=source.replace('Four technology cheatsheets','Six technology cheatsheets')
    source=source.replace('min-height:108px','min-height:86px')
    source=source.replace('gap:24px}.card','gap:20px}.card')
    source=source.replace('padding:25px 27px 22px','padding:21px 24px 18px')
    source=source.replace('margin-top:16px}.block','margin-top:12px}.block')
    page.write_text(source)
    print('Rendered six concise technology cards')

if __name__=='__main__':main()
