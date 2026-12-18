"""列出 Yahboom 官方百度分享，并检查公开下载入口。"""
import argparse
from concurrent.futures import ThreadPoolExecutor
import json
from pathlib import Path
import re

import requests

BASE = 'https://pan.baidu.com'
SHORT = 'pNvwUCf0RHXH7ioAYpP8Aw'
PARAMS = dict(channel='chunlei', web=1, app_id=250528)
FIELDS = ('server_filename', 'path', 'isdir', 'size')


def main():
    parser = argparse.ArgumentParser(description=__doc__)
    parser.add_argument('output', type=Path)
    args = parser.parse_args()
    share = f'{BASE}/s/1{SHORT}'
    with requests.Session() as session:
        page = session.get(share, params={'pwd': 'uabd'}, timeout=15)
        verify = session.post(f'{BASE}/share/verify', params=dict(PARAMS, surl=SHORT),
                              data=dict(pwd='uabd', vcode='', vcode_str=''),
                              headers={'Referer': page.url}, timeout=15)
        verify.raise_for_status()
        status = verify.json()['errno']
        if status != 0:
            raise RuntimeError(f'Baidu share verification failed: {status}')
        page = session.get(share, timeout=15)
        data = json.loads(re.search(r'window.yunData\s*=\s*(\{[^\n]+\});', page.text).group(1))
        info = data['saasShareInfo']
        roots = (data.get('file_list') or info.get('file_list') or {}).get('list', [])
        report = {'share': share, 'verify_errno': status, 'directories': {}, 'download_probes': {}}
        headers = {'Referer': page.url}
        common = dict(PARAMS, shorturl=SHORT, shareid=info['shareid'], uk=info['uk'],
                      page=1, num=100, order='name', desc=0)

        def read_dir(item):
            # 每个请求仅使用当前公开分享会话的 Cookie。
            response = requests.get(f'{BASE}/share/list', params=dict(common, dir=item['path']),
                                    headers=headers, cookies=session.cookies, timeout=12)
            result = response.json()
            return item['path'], result.get('errno'), result.get('list', [])

        queue = roots
        candidates = []
        with ThreadPoolExecutor(max_workers=4) as pool:
            for depth in range(3):
                next_dirs = []
                for path, errno, files in pool.map(read_dir, queue):
                    report['directories'][path] = {'errno': errno,
                        'files': [{key: entry[key] for key in FIELDS} for entry in files]}
                    for entry in files:
                        name = entry['server_filename']
                        if entry['isdir']:
                            if depth > 0 or name.startswith(('1.', '2.', '3.', '4.', '5.', '8.')):
                                next_dirs.append(entry)
                        else:
                            candidates.append(entry)
                queue = next_dirs
        priority = [item for item in candidates if re.search(r'标定|calib|内参|camera.?info|\.ya?ml$', item['server_filename'], re.I)]
        report['calibration_candidates'] = [{key: item[key] for key in FIELDS} for item in priority]
        probe_items = priority[:2]
        for pattern in (r'\.pdf$', r'\.(?:py|zip|rar|7z)$'):
            item = next((entry for entry in candidates if re.search(pattern, entry['server_filename'], re.I)), None)
            if item:
                probe_items.append(item)
        for item in probe_items:
            name = item['server_filename']
            link = item.get('dlink')
            if not link:
                # 官网文件列表未提供可直接下载的地址时，保留目录证据。
                report['download_probes'][name] = 'missing public dlink'
                continue
            destination = args.output.with_name(Path(name).name)
            if destination.exists():
                report['download_probes'][name] = 'existing local file'
                continue
            try:
                with session.get(link, headers=headers, stream=True, timeout=15) as response:
                    response.raise_for_status()
                    mime = response.headers.get('Content-Type','').lower()
                    if 'html' in mime or 'json' in mime:
                        report['download_probes'][name] = f'non-file response: {mime}'
                        continue
                    temporary = destination.with_suffix(destination.suffix+'.part')
                    with temporary.open('xb') as stream:
                        for chunk in response.iter_content(65536):
                            stream.write(chunk)
                    if temporary.stat().st_size != int(item['size']):
                        report['download_probes'][name] = 'size mismatch'
                        continue
                    temporary.replace(destination)
                    report['download_probes'][name] = 'downloaded'
            except requests.RequestException as error:
                report['download_probes'][name] = type(error).__name__
        with args.output.open('x', encoding='utf-8') as stream:
            json.dump(report, stream, ensure_ascii=False, indent=2)
        print('directories', len(report['directories']), 'files', len(candidates))
        print('calibration candidates', report['calibration_candidates'])
        print('downloads', report['download_probes'])


if __name__ == '__main__':
    main()
