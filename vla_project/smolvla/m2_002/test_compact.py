import whole as w
from html.parser import HTMLParser
import subprocess
class Page(HTMLParser):
    def __init__(self):
        super().__init__()
        self.ids=set()
    def handle_starttag(self,tag,attrs):
        i=dict(attrs).get('id')
        if i:
            assert i not in self.ids,i
            self.ids.add(i)
rec=w.AssistedEpisode(w.ROOT.parent/"M2-010.1/HUMAN_ASSISTED",None)
rec.restore_saved()
panel=w.WholePanel(rec,None)
with panel.srv:
    page=Page()
    html=panel.html.decode()
    page.feed(html)
    for i in ['mode','optionalMarks','assessment','grasp','gate','session','armPanel','start','stop','release','review','trajectory','ballPos','prepareOff','rearm','axes']:
        assert i in page.ids,i
    print(html.split('<body>')[1][:930])
    print(rec.status()["review"],rec.status()["paired"],rec.status()["closed"])
    assert rec.status()['review'] and panel.onsite.used and not rec.status()['ready']
    subprocess.run(['node','--check'],input=html.split('<script>')[-1].split('</script>')[0],text=True,check=True)
