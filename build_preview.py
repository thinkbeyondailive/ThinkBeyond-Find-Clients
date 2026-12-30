from pathlib import Path
root=Path(__file__).resolve().parent
s=(root/'store/find-clients.html').read_text()
s=s.replace('<link rel="stylesheet" href="/studio/find-clients/v2.css">','<style>'+(root/'store/find-clients.css').read_text()+'</style>').replace('<script defer src="/studio/find-clients/v2.js"></script>','')
s=s.replace('</body>','<script>'+(root/'store/find-clients.js').read_text()+'</script></body>')
u='https://thinkbeyond-ai.thinkbeyondai-live.workers.dev'
for path in ['/', '/#collection','/#steps','/support','/privacy','/terms']:
    s=s.replace('href="'+path+'"','href="'+u+path+'"')
s=s.replace('href="/find-clients"','href="#"').replace('<a href="/find-clients/source.zip">Corresponding source (AGPL)</a>','<span>Corresponding source included in download (AGPL)</span>')
s=s.replace('Checking search service…','Design preview · Import only').replace('Waiting for the online data service to respond.','Online search is not available in this standalone preview.')
(root/'Preview.html').write_text(s)
