"""Run: uv run --with jsonschema python tests/plugins.py"""
import json
import runpy
from pathlib import Path
from jsonschema import Draft202012Validator as Validator, FormatChecker

public = Path(__file__).resolve().parents[1] / 'public'

def check(kind, data, *bad):
    schema = json.loads((public / f'schemas/{kind}-v1.schema.json').read_text())
    Validator.check_schema(schema)
    validator = Validator(schema, format_checker=FormatChecker())
    validator.validate(data)
    for invalid in bad:
        assert not validator.is_valid(invalid), invalid

feed = json.loads((public / 'plugins.json').read_text())
plugins = {p['id']: p for p in feed['plugins']}
assert len(plugins) == len(feed['plugins'])
assert plugins['wol']['execution'] == 'ming-agent'
assert plugins['tailscale']['management'] == ['server', 'local', 'managed']
check('plugins', feed, dict(feed, schema=2), dict(feed, plugins=[dict(plugins['wol'], target='both')]))
launcher = json.loads((public / 'schemas/launcher-v1.example.json').read_text())
check('launcher', launcher, dict(launcher, script='run'), dict(launcher, url='file:///home'))
options = dict(schema=1, enabled=True, revision='ae58b814-9870-485a-b0bf-54fb82c6736a', port=9, agent='1'*64, assigned={})
check('options', options, dict(options, authKey='reject'), dict(options, port=80), dict(options, revision='old'))
check('options', dict(options, port=41641, agent='', assigned={'1'*64: 'Desktop'}))
downloads = dict(schema=1, revision=options['revision'], proxy='socks5h://localhost:1080')
check('downloads', downloads, dict(downloads, proxy='http://user@proxy:80'), dict(downloads, proxy='socks5://proxy:65536'))
check('downloads', dict(downloads, proxy=''))

ray = plugins['rayfish']
assert ray['settings'] == {'control': 'page', 'schema': 1}
check('plugins', feed, *(dict(feed, plugins=[dict(ray, **patch)]) for patch in [
    dict(management=['server', 'local', 'managed']), dict(execution='ming-agent'),
    dict(settings=plugins['tailscale']['settings']), dict(id='other')]))
proxy = dict(http=None, forwards=['18080=box.lab.ray:80'])
local = dict(options, port=1080, agent='', proxy=proxy)
check('options', local, dict(options, proxy=proxy), dict(local, port=0),
      dict(local, assigned={'1'*64: 'Desktop'}), dict(local, proxy=dict(proxy, code='secret')),
      dict(local, proxy=dict(proxy, forwards=['18080=example.org:80'])))

# V2 is validated offline, never by following a remote schema URL.
from referencing import Registry, Resource

def read(path):
    return json.loads((public / path).read_text())

native = read('schemas/plugin-v2.schema.json')
refs = Registry().with_resource(native['$id'], Resource.from_contents(native))

def v2(name, data, *bad):
    schema = read(f'schemas/{name}-v2.schema.json')
    Validator.check_schema(schema)
    validate = Validator(schema, registry=refs, format_checker=FormatChecker())
    validate.validate(data)
    for invalid in [dict(data,schema=1), *bad]:
        assert not validate.is_valid(invalid), invalid

example = read('schemas/plugin-v2.example.json')
ui = example['ui']
v2('plugin',example,dict(example,ui=dict(ui,script='run')),dict(example,ui=dict(ui,icon='https://example.org/x')),
   dict(example,ui=dict(ui,surfaces=dict(ui['surfaces'],inbox='webview'))),dict(example,target='both'),
   dict(example,capabilities=['transfer.send']),dict(example,license='community'), dict(example,settings={'schema':2}))
catalog = read('plugins-v2.json')
v2('plugins', catalog)
by_id = {spec['id']: spec for spec in catalog['plugins']}
assert len(by_id) == len(catalog['plugins'])
assert {spec['adapter'] for spec in by_id.values()} >= {'transfer', 'proxy', 'tailnet', 'magic-packet', 'remote-desktop'}
# Examples describe the bundled versions. The live catalog can move past them
# only when it matches the newest verified release of the same plugin.
history = runpy.run_path(str(public.parent / 'scripts/plugin-index.py'))['history']
published = {entry['manifest']['id']: entry['manifest'] for entry in history()}
for pid, current in published.items():
    assert by_id[pid] == current, pid
assert by_id['localsend'] == published.get('localsend', example)
assert by_id['rainremote'] == published.get('rainremote', read('schemas/desktop-v2.example.json'))
v2('plugins',{'schema':2,'plugins':[example]}, {'schema':2,'plugins':[example,example]})
v2('launcher', read('schemas/launcher-v2.example.json'), dict(launcher,schema=2,ui=ui))
v2('downloads',dict(downloads,schema=2))
transfer = dict(options,schema=2,agent='',port=0,auto_accept=False)
v2('options',transfer,dict(transfer,port=7),dict(transfer,auto_accept='yes'))
device = dict(id='p',name='Phone',ip='10.8.0.1',secure=True)
v2('transfer-patch',dict(ready=True,devices=[device],receiving=dict(done=1,size=5),sending='waiting'),
   {}, dict(ready=True,devices={}), dict(devices=[dict(device,secure='yes')]), dict(devices=[dict(device,ip='local')]),
   dict(inbox=[dict(id='a',sender='Phone',text='x',name='a')]), dict(receiving=dict(done=-1,size=3)),
   dict(sending='queued'),dict(ready=True,instance='old'),dict(cursor='forged'))
v2('transfer-patch',dict(offer=None,receiving=None,sending=None,inbox=[dict(id='m',sender='Phone',name='a',size=1)]))
for doc in ['PLUGINS.md', 'PLUGINS.en.md']:
    for line in (public.parent/doc).read_text().splitlines():
        if line.startswith('< {'):
            v2('transfer-patch', json.loads(line[2:]))
assert (public/'skills/minghub-plugin-v2/SKILL.md').read_text().startswith('---\nname: minghub-plugin-v2\ndescription: Use when ')
print('V2: manifest, UI, transfer patches, feed, launcher, settings and Skill verified; V1 inputs rejected')

# A remote session is not an arbitrary embedded view or a transfer provider.
desktop = read('schemas/desktop-v2.example.json')
ui = desktop['ui']
v2('plugin', desktop, dict(desktop,management=['server']),dict(desktop,ui=example['ui']),
   dict(desktop,capabilities=['desktop.control']),dict(desktop,ui=dict(ui,surfaces=dict(ui['surfaces'],session='webview'))),
   dict(desktop,settings=dict(desktop['settings'],key='secret')))
print('Desktop V2: no webview, secret-bearing settings or partial permission sets')

# Neko is a local peer action, not a configurable shell or a desktop provider.
terminal = read('schemas/terminal-v2.example.json')
assert terminal['id'] == 'neko-terminal' and terminal['version'] == '2.0.1'
assert '小橘终端' in terminal['summary']['zh']
ui = terminal['ui']
v2('plugin', terminal,
   dict(terminal, id='other'), dict(terminal, name='Other'),
   dict(terminal, target='server'), dict(terminal, management=['local', 'managed']),
   dict(terminal, execution='ming-agent'), dict(terminal, platforms=['linux-x64']),
   dict(terminal, platforms=['linux-x64', 'windows-x64']), dict(terminal, platforms=['linux-x64', 'macos-arm64']),
   dict(terminal, capabilities=['terminal.handoff', 'device.discovery']),
   dict(terminal, settings=desktop['settings']), dict(terminal, settings=dict(terminal['settings'], command='run')),
   dict(terminal, ui=dict(ui, icon='droplet')), dict(terminal, ui=dict(ui, surfaces={})),
   dict(terminal, ui=dict(ui, surfaces=dict(ui['surfaces'], settings='desktop-options'))),
   dict(terminal, ui=dict(ui, surfaces=dict(ui['surfaces'], session='native-window'))),
   dict(desktop, id=terminal['id']), dict(desktop, ui=dict(desktop['ui'], icon='terminal')))

# Exercise the mixed catalog before listing, without writing a feed or pinning release copy.
if terminal['id'] in by_id:
    assert by_id[terminal['id']] == published.get(terminal['id'], terminal)
else:
    v2('plugins', dict(catalog, plugins=[*catalog['plugins'], terminal]))

for doc in [public/'skills/minghub-plugin-v2/SKILL.md', public.parent/'PLUGINS.md', public.parent/'PLUGINS.en.md']:
    body = doc.read_text()
    for concept in ('remote-desktop','native-window','peer-action','ticket','ttlMs','RTT','15','53481','GStreamer','runtimePercent','cancelInstall','SHA-256',
                    'neko-terminal','terminal-handoff','terminal.handoff','terminal-v2.example.json','"control":"none"'):
        assert concept in body, (doc, concept)
page = (public.parent/'src/pages/[...lang].astro').read_text()
guides = ('ming-agent', 'rainremote')
for anchor in guides:
    assert f'href="#{anchor}"' in page and f'<details id="{anchor}">' in page
for doc in ('README.md', 'README.en.md'):
    body = (public.parent / doc).read_text()
    assert all(f'#{anchor})' in body for anchor in guides), doc
    assert 'MINGHUB_PUBLIC_URL' in body and 'RainRemote ' + desktop['version'] in body, doc
for concept in ('RainRemote ' + desktop['version'], 'plugin-rainremote-v' + desktop['version'], 'TCP 53481',
                'Ming Agent', 'MINGHUB_PUBLIC_URL', '4001', '@all ip',
                'MINGHUB_AI_BASE_URL', 'MINGHUB_AI_MODEL', 'MINGHUB_AI_API_KEY',
                'MING_AI_BASE_URL', 'MING_AI_MODEL', 'MING_AI_API_KEY'):
    assert concept in page, concept
print('Ming Agent and RainRemote V2: setup guide links and release versions verified')
for concept in ('小橘终端', 'Neko Terminal', 'schemas/terminal-v2.example.json',
                'Linux 绿色版', 'Portable Linux', 'ming://', 'neoko-terminal://', 'SHA-256',
                '0.1.46+', 'plugin-neko-terminal-v2.0.1',
                'ca-x/lazycat-neko-webshell/releases/tag/neko-terminal-v0.1.0',
                'lazycat-contrib/lazycat-neko-webshell/releases/tag/v0.16.10'):
    assert concept in page, concept
print('Neko Terminal V2: Linux-only peer action, catalog compatibility and bilingual guidance verified')
