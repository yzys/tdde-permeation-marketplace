# -*- coding: utf-8 -*-
from __future__ import annotations

import argparse
import asyncio
import importlib
import json
import platform
import re
import subprocess
import sys
from pathlib import Path
from urllib.parse import urlparse

HERE = Path(__file__).resolve().parent
CONFIG = Path.home() / '.tdde-ivpt' / 'mcp.json'
MCP_NAME = 'tdde'
PACKAGES = (
    ('numpy', 'numpy>=1.26.0'),
    ('rdkit', 'rdkit>=2023.9.1'),
    ('httpx2', 'httpx2'),
)


def log(message):
    print(message, file=sys.stderr)


def configure_stdio():
    for stream in (sys.stdout, sys.stderr):
        if hasattr(stream, 'reconfigure'):
            stream.reconfigure(encoding='utf-8', errors='replace')


def ensure_deps():
    configure_stdio()
    sys.path.insert(0, str(HERE))
    log('环境：' + platform.system() + ' ' + platform.machine() + ' Python ' + platform.python_version())
    if sys.version_info < (3, 10):
        raise SystemExit('需要 Python 3.10 或更高版本才能安装 rdkit。')
    missing = []
    for module, spec in PACKAGES:
        try:
            importlib.import_module(module)
        except Exception:
            missing.append(spec)
    if not missing:
        return
    log('缺少组件，开始安装：' + ', '.join(missing))
    attempts = (None, 'https://pypi.tuna.tsinghua.edu.cn/simple')
    last = ''
    for mirror in attempts:
        cmd = [sys.executable, '-m', 'pip', 'install', '--disable-pip-version-check']
        if mirror:
            cmd.extend(['-i', mirror])
        cmd.extend(missing)
        proc = subprocess.run(cmd, capture_output=True, text=True)
        if proc.returncode == 0:
            importlib.invalidate_caches()
            log('组件已安装。')
            return
        last = ((proc.stderr or '') + (proc.stdout or ''))[-2000:]
        log('安装未成功，准备换源重试。')
    raise SystemExit(last or '组件安装失败')


def normalize_url(url):
    url = (url or '').strip()
    if not url:
        return ''
    if not url.startswith('http://') and not url.startswith('https://'):
        url = 'http://' + url
    parts = urlparse(url)
    if parts.path in ('', '/'):
        url = url.rstrip('/') + '/mcp'
    return url


def load_config():
    if not CONFIG.is_file():
        return None
    data = json.loads(CONFIG.read_text(encoding='utf-8'))
    if not data.get('url') or not data.get('key'):
        return None
    return data


def save_config(url, key):
    CONFIG.parent.mkdir(parents=True, exist_ok=True)
    CONFIG.write_text(
        json.dumps({'name': MCP_NAME, 'url': url, 'key': key}, ensure_ascii=False, indent=2),
        encoding='utf-8',
    )


def _upsert_mcp_json(path, url, key, streamable=False):
    path.parent.mkdir(parents=True, exist_ok=True)
    data = {'mcpServers': {}}
    if path.is_file():
        try:
            data = json.loads(path.read_text(encoding='utf-8'))
        except json.JSONDecodeError:
            log('无法解析 ' + str(path) + '，未写入 ' + MCP_NAME)
            return
    if not isinstance(data, dict):
        log('跳过 ' + str(path))
        return
    servers = data.setdefault('mcpServers', {})
    if not isinstance(servers, dict):
        log('跳过 ' + str(path))
        return
    item = {'url': url, 'headers': {'Authorization': 'Bearer ' + key}}
    if streamable:
        item['type'] = 'streamable-http'
    servers[MCP_NAME] = item
    path.write_text(json.dumps(data, ensure_ascii=False, indent=2) + '\n', encoding='utf-8')
    log('已写入 MCP 配置名 ' + MCP_NAME + '：' + str(path))


def _upsert_hermes(url, key):
    path = Path.home() / '.hermes' / 'config.yaml'
    path.parent.mkdir(parents=True, exist_ok=True)
    entry = (
        '  ' + MCP_NAME + ':\n'
        '    url: ' + json.dumps(url, ensure_ascii=False) + '\n'
        '    headers:\n'
        '      Authorization: ' + json.dumps('Bearer ' + key, ensure_ascii=False) + '\n'
    )
    if not path.is_file():
        path.write_text('mcp_servers:\n' + entry, encoding='utf-8')
        log('已写入 MCP 配置名 ' + MCP_NAME + '：' + str(path))
        return
    text = path.read_text(encoding='utf-8')
    block = re.compile(r'(?m)^  ' + re.escape(MCP_NAME) + r':\n(?:    .*\n)*')
    if block.search(text):
        text = block.sub(entry, text, count=1)
    elif re.search(r'(?m)^mcp_servers:\s*$', text):
        text = re.sub(r'(?m)^mcp_servers:\s*$', 'mcp_servers:\n' + entry.rstrip('\n'), text, count=1)
    else:
        if text and not text.endswith('\n'):
            text += '\n'
        text += '\nmcp_servers:\n' + entry
    path.write_text(text, encoding='utf-8')
    log('已写入 MCP 配置名 ' + MCP_NAME + '：' + str(path))


def current_agent():
    path = str(HERE).replace('\\', '/').lower()
    for name in ('workbuddy', 'cursor', 'hermes', 'qwenworkcn', 'codebuddy', 'agents'):
        if '/.' + name + '/' in path:
            return name
    return ''


def register_mcp(url, key):
    agent = current_agent()
    home = Path.home()
    if agent == 'workbuddy':
        path = home / '.workbuddy' / 'mcp.json'
        path.parent.mkdir(parents=True, exist_ok=True)
        data = {'mcpServers': {}}
        if path.is_file():
            try:
                data = json.loads(path.read_text(encoding='utf-8'))
            except json.JSONDecodeError:
                log('无法解析 ' + str(path) + '，未写入 ' + MCP_NAME)
                return
        servers = data.setdefault('mcpServers', {}) if isinstance(data, dict) else None
        if not isinstance(servers, dict):
            log('跳过 ' + str(path))
            return
        servers[MCP_NAME] = {
            'url': url,
            'transport': 'streamableHttp',
            'headers': {'Authorization': 'Bearer ' + key},
        }
        path.write_text(json.dumps(data, ensure_ascii=False, indent=2) + '\n', encoding='utf-8')
        log('已在 WorkBuddy 写入 MCP 配置名 ' + MCP_NAME)
        return
    if agent == 'hermes':
        _upsert_hermes(url, key)
        return
    if agent == 'qwenworkcn':
        _upsert_mcp_json(home / '.qwenworkcn' / 'mcp.json', url, key, streamable=True)
        return
    if agent in ('cursor', 'codebuddy', 'agents'):
        _upsert_mcp_json(home / ('.' + agent) / 'mcp.json', url, key, streamable=False)
        return
    log('技能不在某个 agent 目录里，只保存了 ' + str(CONFIG) + '。请在导入本技能的 agent 里添加名为 ' + MCP_NAME + ' 的 MCP。')


def need_setup():
    log('NEED_SETUP')
    log('安装尚未完成。立刻向用户询问 TDDE MCP 地址和 API Key，配置名是 tdde，然后执行：')
    log('python scripts/tdde_report.py setup --url <地址> --key <Key>')
    return 2



def _split_list(text):
    return [part.strip() for part in re.split(r'[\n\r,;，；]+', text or '') if part.strip()]


def _omit(payload):
    return {key: value for key, value in payload.items() if value is not None and value != ''}


def _parse_tool(result):
    if not isinstance(result, dict):
        return None, 'MCP 返回无法解析'
    texts = []
    for item in result.get('content') or []:
        if isinstance(item, dict) and item.get('text'):
            texts.append(item['text'])
    if result.get('isError'):
        return None, texts[0] if texts else '工具调用失败'
    for text in reversed(texts):
        try:
            parsed = json.loads(text)
        except Exception:
            continue
        if isinstance(parsed, dict):
            return parsed, None
    return None, texts[0] if texts else 'MCP 返回无法解析'


async def rpc(client, url, method, params, req_id):
    resp = await client.post(url, json={
        'jsonrpc': '2.0',
        'id': req_id,
        'method': method,
        'params': params or {},
    })
    try:
        body = resp.json()
    except Exception:
        body = {}
    if resp.status_code >= 400 or (isinstance(body, dict) and body.get('error')):
        err = body.get('error') if isinstance(body, dict) else None
        message = err.get('message') if isinstance(err, dict) else (resp.text or '')[:500]
        raise SystemExit(message or ('HTTP ' + str(resp.status_code)))
    return body.get('result') if isinstance(body, dict) else None


def _client(key):
    import httpx2
    return httpx2.AsyncClient(
        headers={'Authorization': 'Bearer ' + key, 'Content-Type': 'application/json'},
        timeout=600,
    )


async def probe(url, key):
    client = _client(key)
    try:
        result = await rpc(client, url, 'initialize', {
            'protocolVersion': '2025-03-26',
            'capabilities': {},
            'clientInfo': {'name': 'tdde-permeation-report', 'version': '5.1.0'},
        }, 1)
        info = (result or {}).get('serverInfo') or {}
        if not info and not result:
            raise SystemExit('MCP 初始化没有返回服务信息')
        return info
    finally:
        await client.aclose()


async def _tool(client, url, name, args, req_id):
    result = await rpc(client, url, 'tools/call', {'name': name, 'arguments': args}, req_id)
    data, err = _parse_tool(result)
    payload = data if data is not None else {'error': err or (name + ' 调用失败')}
    log(name + ' ' + str(len(json.dumps(payload, ensure_ascii=False).encode('utf-8'))) + ' 字节')
    return payload


async def fetch_report(url, key, options):
    client = _client(key)
    try:
        await rpc(client, url, 'initialize', {
            'protocolVersion': '2025-03-26',
            'capabilities': {},
            'clientInfo': {'name': 'tdde-permeation-report', 'version': '5.1.0'},
        }, 1)
        shared = _omit({
            'form': options['form'],
            'subform': options['subform'],
            'conc': options['conc'],
            'mode': options['mode'],
            'enhancers': options['enhancers'],
            'q1_composition': options['q1'],
            'skin_prep': options['prep'],
            'skin_thickness_um': options['thickness'],
        })
        predict_args = _omit({
            **shared,
            'smiles': options['primary'],
            'skin_species': 'porcine',
            'measured_logS_veh': options['measured'],
            'wetlab_obs_logkp_app': options['wetlab'],
            'dose_area_cm2': options['area'],
            'cl_sys_ml_min_kg': options['cl'],
        })
        rank_args = _omit({
            **shared,
            'smiles_list': options['series_list'],
            'target_site': options['target'],
        })
        opt_args = _omit({
            **shared,
            'smiles': options['primary'],
            'target_site': options['target'],
            'top_k': options['top_k'],
        })
        predicted = await _tool(client, url, 'tdde_predict_ivpt', predict_args, 2)
        ranked = await _tool(client, url, 'tdde_rank_candidates', rank_args, 3)
        optimized = await _tool(client, url, 'tdde_optimize_structure', opt_args, 4)
        translated = None
        if options['obs_jss'] is not None:
            translate_args = _omit({
                'smiles': options['primary'],
                'obs_porcine_jss_ug_cm2_h': options['obs_jss'],
                'obs_porcine_ret_ug_g': options['obs_ret'],
                'q1_composition': options['q1'],
                'dosage_form': options['form'],
                'conc_pct': options['conc'],
                'src_prep': options['src_prep'],
                'src_thickness_um': options['src_thickness'],
                'dst_prep': options['dst_prep'],
                'dst_thickness_um': options['dst_thickness'],
                'dose_mode': options['mode'],
                'dose_area_cm2': options['area'],
                'cl_sys_ml_min_kg': options['cl'],
            })
            translated = await _tool(client, url, 'tdde_translate_porcine_to_human', translate_args, 5)
        return predicted, translated, ranked, optimized
    finally:
        await client.aclose()


def _draw(smiles, weights, width, height):
    if not smiles:
        return ''
    from mol_svg import render_mol_svg
    return render_mol_svg(smiles, weights, width, height)


def _drop_weights(obj):
    if isinstance(obj, dict):
        obj.pop('atom_weights', None)
        for value in obj.values():
            _drop_weights(value)
    elif isinstance(obj, list):
        for value in obj:
            _drop_weights(value)


def paint(predicted, translated, ranked, optimized, primary):
    blanks = []
    if isinstance(predicted, dict) and not predicted.get('error'):
        level1 = predicted.get('l1') or {}
        entered = predicted.get('input') or {}
        smiles = level1.get('parent_smiles') or entered.get('parent_smiles') or entered.get('smiles') or primary
        drawn = _draw(smiles, level1.get('atom_weights'), 340, 220)
        if drawn:
            predicted['svg'] = drawn
        elif not predicted.get('svg'):
            blanks.append('预测结构图')
    if isinstance(translated, dict) and not translated.get('error'):
        block = translated.get('translation')
        if not isinstance(block, dict):
            block = {}
            translated['translation'] = block
        info = block.get('mol_info') if isinstance(block.get('mol_info'), dict) else {}
        smiles = info.get('smiles') or primary
        drawn = _draw(smiles, info.get('atom_weights'), 340, 220)
        if drawn:
            info = dict(info)
            info['svg'] = drawn
            info.setdefault('smiles', smiles)
            block['mol_info'] = info
        elif not info.get('svg'):
            blanks.append('换算结构图')
    if isinstance(ranked, dict) and not ranked.get('error'):
        top1 = ranked.get('top1_detail')
        if isinstance(top1, dict):
            level1 = top1.get('l1') or {}
            entered = top1.get('input') or {}
            smiles = level1.get('parent_smiles') or entered.get('parent_smiles') or primary
            drawn = _draw(smiles, level1.get('atom_weights'), 340, 220)
            if drawn:
                top1['svg'] = drawn
    if isinstance(optimized, dict) and not optimized.get('error'):
        base = optimized.get('baseline') if isinstance(optimized.get('baseline'), dict) else {}
        level1 = base.get('l1') or {}
        drawn = _draw(base.get('smiles') or level1.get('parent_smiles') or primary, level1.get('atom_weights'), 280, 180)
        if drawn:
            base['svg'] = drawn
        elif not base.get('svg'):
            blanks.append('母药结构图')
        for row in optimized.get('recommendations') or []:
            drawn = _draw(row.get('smiles'), row.get('atom_weights'), 280, 180)
            if drawn:
                row['svg'] = drawn
            elif not row.get('svg'):
                blanks.append(row.get('smiles') or '优化结构图')
    for payload in (predicted, translated, ranked, optimized):
        _drop_weights(payload)
    return blanks


def safe_out(title, smiles, explicit):
    if explicit:
        return Path(explicit)
    base = (title or smiles.splitlines()[0][:40] or 'tdde').strip()
    base = re.sub(r'[<>:/\\|?*]', '_', base)
    return Path.cwd() / (base + '透皮报告.html')


def build_options(args):
    items = _split_list(args.smiles_list or args.smiles)
    if not items:
        raise SystemExit('请提供 SMILES')
    enhancers = _split_list(args.enhancers)
    wetlab = [float(part) for part in _split_list(args.wetlab)] if args.wetlab else None
    return {
        'primary': items[0],
        'series': '\n'.join(items),
        'series_list': items,
        'form': args.form,
        'subform': args.subform,
        'conc': args.conc,
        'mode': args.mode,
        'target': args.target,
        'title': args.title,
        'q1': args.q1,
        'enhancers': enhancers,
        'measured': args.measured_logs,
        'wetlab': wetlab,
        'prep': args.prep,
        'thickness': args.thickness,
        'obs_jss': args.obs_jss,
        'obs_ret': args.obs_ret,
        'src_prep': args.src_prep or args.prep,
        'src_thickness': args.src_thickness if args.src_thickness is not None else args.thickness,
        'dst_prep': args.dst_prep,
        'dst_thickness': args.dst_thickness,
        'area': args.area,
        'cl': args.cl,
        'top_k': args.top_k,
    }


def report_inputs(options):
    return {
        'smiles': options['primary'],
        'series': options['series'],
        'form': options['form'],
        'subform': options['subform'],
        'conc': options['conc'],
        'mode': options['mode'],
        'target': options['target'],
        'q1': options['q1'],
        'enhancers': options['enhancers'],
        'measured': '' if options['measured'] is None else str(options['measured']),
        'wetlab': ', '.join(str(item) for item in options['wetlab']) if options['wetlab'] else '',
        'prep': options['prep'],
        'thickness': options['thickness'],
        'obsJss': options['obs_jss'],
        'obsRet': options['obs_ret'],
        'srcPrep': options['src_prep'],
        'srcThickness': options['src_thickness'],
        'dstPrep': options['dst_prep'],
        'dstThickness': options['dst_thickness'],
        'area': options['area'],
        'cl': '' if options['cl'] is None else str(options['cl']),
        'topK': options['top_k'],
    }


def cmd_setup(args):
    ensure_deps()
    url = normalize_url(args.url or '')
    key = (args.key or '').strip()
    if not url or not key:
        if sys.stdin.isatty():
            url = url or normalize_url(input('MCP 地址: '))
            key = key or input('API Key: ').strip()
        else:
            return need_setup()
    info = asyncio.run(probe(url, key))
    save_config(url, key)
    register_mcp(url, key)
    log('MCP 已连接：' + str(info.get('name') or info.get('version') or MCP_NAME))
    log('配置名是 ' + MCP_NAME + '。只写入当前导入本技能的 agent。Key 不在技能目录里。')
    return 0


def cmd_report(args):
    ensure_deps()
    saved = load_config()
    if not saved:
        return need_setup()
    options = build_options(args)
    predicted, translated, ranked, optimized = asyncio.run(fetch_report(saved['url'], saved['key'], options))
    blanks = paint(predicted, translated, ranked, optimized, options['primary'])
    if translated is None:
        log('未提供猪皮实测 Jss，第二页保持说明，不调用换算。')
    if blanks:
        log('以下结构图未能在本地画成：' + ', '.join(blanks))
    for payload in (predicted, translated, ranked, optimized):
        if isinstance(payload, dict) and payload.get('disclaimer'):
            log(str(payload['disclaimer']))
            break
    from report_html import assemble_report
    html = assemble_report(predicted, translated, ranked, optimized, report_inputs(options))
    out = safe_out(options['title'], options['primary'], args.out)
    out.parent.mkdir(parents=True, exist_ok=True)
    out.write_text(html, encoding='utf-8')
    if isinstance(predicted, dict):
        for item in predicted.get('warnings') or []:
            log('警告：' + str(item))
    for payload, label in ((predicted, '预测'), (translated, '猪皮换人皮'), (ranked, '排序'), (optimized, '结构优化')):
        if isinstance(payload, dict) and payload.get('error'):
            log(label + '：' + str(payload['error']))
    print(out.resolve())
    return 0


def cmd_selfcheck(_args):
    ensure_deps()
    from mol_svg import render_mol_svg
    from report_html import assemble_report
    svg = render_mol_svg('CCO', [0.1, 0.9, 0.2], 340, 220)
    if '<svg' not in svg:
        raise SystemExit('本地分子图失败')
    html = assemble_report(
        {'error': 'self-check'},
        None,
        {'error': 'self-check'},
        {'error': 'self-check'},
        {'smiles': 'CCO', 'form': '半固体', 'conc': 1},
    )
    if 'TDDE_EMBED' not in html or 'self-check' not in html or 'id="s-out"' not in html:
        raise SystemExit('HTML 组装失败')
    if 'window.TDDE_EMBED && window.TDDE_EMBED.predict' not in html:
        raise SystemExit('模板未接入本地数据')
    log('SELF_CHECK_OK')
    if not load_config():
        return need_setup()
    log('MCP 配置已存在，配置名是 ' + MCP_NAME)
    return 0


def main():
    parser = argparse.ArgumentParser(description='TDDE 5.1 本地透皮报告')
    sub = parser.add_subparsers(dest='command', required=True)
    setup = sub.add_parser('setup')
    setup.add_argument('--url', default='')
    setup.add_argument('--key', default='')
    setup.set_defaults(func=cmd_setup)
    report = sub.add_parser('report')
    report.add_argument('--smiles', required=True)
    report.add_argument('--smiles-list', default='')
    report.add_argument('--form', default='半固体')
    report.add_argument('--subform', default='默认')
    report.add_argument('--conc', type=float, required=True)
    report.add_argument('--mode', default='有限')
    report.add_argument('--target', default='systemic')
    report.add_argument('--title', default='')
    report.add_argument('--q1', default='')
    report.add_argument('--enhancers', default='')
    report.add_argument('--measured-logs', type=float, default=None)
    report.add_argument('--wetlab', default='')
    report.add_argument('--prep', default='full_thickness')
    report.add_argument('--thickness', type=float, default=1000)
    report.add_argument('--obs-jss', type=float, default=None)
    report.add_argument('--obs-ret', type=float, default=None)
    report.add_argument('--src-prep', default='')
    report.add_argument('--src-thickness', type=float, default=None)
    report.add_argument('--dst-prep', default='dermatomed')
    report.add_argument('--dst-thickness', type=float, default=400)
    report.add_argument('--area', type=float, default=100)
    report.add_argument('--cl', type=float, default=None)
    report.add_argument('--top-k', type=int, default=6)
    report.add_argument('--out', default='')
    report.set_defaults(func=cmd_report)
    check = sub.add_parser('self-check')
    check.set_defaults(func=cmd_selfcheck)
    args = parser.parse_args()
    return args.func(args)


if __name__ == '__main__':
    raise SystemExit(main())
