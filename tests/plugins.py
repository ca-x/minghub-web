"""Run: uv run --with jsonschema python tests/plugins.py"""
import json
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
