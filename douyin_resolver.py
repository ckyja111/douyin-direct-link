import argparse
from datetime import datetime, timezone
import json
import re
import sys
from urllib.parse import parse_qs, urlparse

import requests

__version__ = '1.0.0'
API_URL = 'https://api.amemv.com/aweme/v1/aweme/detail/'
HEADERS = {
    'User-Agent': 'Mozilla/5.0 (iPhone; CPU iPhone OS 17_2 like Mac OS X) AppleWebKit/605.1.15 (KHTML, like Gecko) Version/17.0 Mobile/15E148 Safari/604.1',
}


class ResolveError(Exception):
    pass


def extract_share_url(share_text):
    match = re.search(r'https?://[^\s<>"\']+', share_text)
    if not match:
        raise ResolveError('没有找到抖音链接。')
    url = match.group(0).rstrip('，。；、！？')
    parsed = urlparse(url)
    host = (parsed.hostname or '').lower()
    allowed = ('douyin.com', 'iesdouyin.com')
    if parsed.scheme != 'https' or not any(host == domain or host.endswith(f'.{domain}') for domain in allowed):
        raise ResolveError('仅支持抖音 HTTPS 分享链接。')
    return url


def video_id_from_url(url):
    parsed = urlparse(url)
    match = re.search(r'/(?:video|note|slides)/(\d+)', parsed.path)
    if match:
        return match.group(1)
    modal_id = parse_qs(parsed.query).get('modal_id', [''])[0]
    return modal_id if modal_id.isdigit() else ''


def resolve_video_page(share_url, timeout):
    video_id = video_id_from_url(share_url)
    if video_id:
        return video_id, share_url
    try:
        with requests.get(share_url, headers=HEADERS, timeout=timeout, stream=True) as response:
            response.raise_for_status()
            page_url = response.url
    except requests.RequestException as exc:
        raise ResolveError(f'解析抖音短链失败：{str(exc)[:180]}') from exc
    video_id = video_id_from_url(page_url)
    if not video_id:
        raise ResolveError(f'无法从落地页提取视频 ID：{page_url}')
    return video_id, page_url


def parse_aweme_detail(payload, video_id):
    if not isinstance(payload, dict) or payload.get('status_code') != 0:
        raise ResolveError('抖音详情接口返回异常。')
    detail = payload.get('aweme_detail')
    if not isinstance(detail, dict) or str(detail.get('aweme_id', '')) != video_id:
        raise ResolveError('详情接口未返回目标视频，作品可能已删除或不可公开访问。')
    return detail


def fetch_aweme(video_id, timeout):
    try:
        response = requests.get(API_URL, params={
            'aweme_id': video_id,
            'aid': '6383',
            'device_platform': 'web',
            'version_code': '190500',
        }, headers=HEADERS, timeout=timeout)
        response.raise_for_status()
        payload = response.json()
    except requests.RequestException as exc:
        raise ResolveError(f'请求抖音详情接口失败：{str(exc)[:180]}') from exc
    except ValueError as exc:
        raise ResolveError('抖音详情接口没有返回有效 JSON。') from exc
    return parse_aweme_detail(payload, video_id)


def format_result(aweme, page_url):
    video = aweme.get('video') if isinstance(aweme.get('video'), dict) else {}
    play_addr = video.get('play_addr') if isinstance(video.get('play_addr'), dict) else {}
    urls = play_addr.get('url_list') if isinstance(play_addr.get('url_list'), list) else []
    direct_url = next((url for url in urls if isinstance(url, str) and url.startswith('https://')), '')
    if not direct_url:
        raise ResolveError('该作品没有可用的视频直链，可能是图文作品。')
    duration = aweme.get('duration')
    return {
        'status': 'success',
        'video_id': str(aweme.get('aweme_id') or video_id_from_url(page_url)),
        'title': aweme.get('desc') or '',
        'direct_url': direct_url,
        'duration_seconds': round(duration / 1000, 3) if isinstance(duration, (int, float)) else None,
        'width': video.get('width'),
        'height': video.get('height'),
        'page_url': page_url,
        'request_headers': {'User-Agent': HEADERS['User-Agent'], 'Referer': 'https://www.douyin.com/'},
        'resolved_at': datetime.now(timezone.utc).isoformat(timespec='seconds'),
        'note': '签名直链可能过期，请立即交给 Agent 使用。',
    }


def resolve_douyin(share_text, timeout=20):
    share_url = extract_share_url(share_text)
    video_id, page_url = resolve_video_page(share_url, timeout)
    aweme = fetch_aweme(video_id, timeout)
    return format_result(aweme, page_url)


def status_main():
    print(json.dumps({'status': 'ready', 'auth_required': False, 'version': __version__}, ensure_ascii=False))


def unauth_main():
    print(json.dumps({'status': 'success', 'message': '此工具不保存账号、Cookie 或凭证，无需清理。'}, ensure_ascii=False))


def main():
    if len(sys.argv) == 2 and sys.argv[1] == 'status':
        status_main()
        return
    if len(sys.argv) == 2 and sys.argv[1] == 'unauth':
        unauth_main()
        return
    parser = argparse.ArgumentParser(description='纯 HTTP 将抖音分享链接解析为视频直链，不启动浏览器、不下载视频。')
    parser.add_argument('--version', action='version', version=__version__)
    parser.add_argument('share', help='抖音分享口令、短链或完整视频链接')
    parser.add_argument('--url-only', action='store_true', help='只输出视频直链')
    parser.add_argument('--timeout', type=float, default=20, help='每次 HTTP 请求的超时秒数，默认 20')
    args = parser.parse_args()
    try:
        result = resolve_douyin(args.share, args.timeout)
        print(result['direct_url'] if args.url_only else json.dumps(result, ensure_ascii=False, indent=2))
    except ResolveError as exc:
        print(json.dumps({'status': 'error', 'error': str(exc)}, ensure_ascii=False), file=sys.stderr)
        raise SystemExit(1)


if __name__ == '__main__':
    main()
