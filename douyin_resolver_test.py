from contextlib import redirect_stdout
import io
import json
import unittest
from unittest.mock import Mock, patch

from douyin_resolver import (ResolveError, extract_share_url, fetch_aweme, format_result,
                             parse_aweme_detail, resolve_video_page, status_main, unauth_main,
                             video_id_from_url)


def video(video_id='123'):
    return {'aweme_id': video_id, 'desc': 'target', 'duration': 13770,
            'video': {'width': 576, 'height': 1024, 'play_addr': {'url_list': ['https://cdn.example/target.mp4']}}}


class DouyinResolverTests(unittest.TestCase):
    def test_extracts_and_validates_share_url(self):
        text = '7.99 复制打开抖音 https://v.douyin.com/abc123/ 复制此链接'
        self.assertEqual(extract_share_url(text), 'https://v.douyin.com/abc123/')
        with self.assertRaises(ResolveError):
            extract_share_url('没有链接')
        with self.assertRaises(ResolveError):
            extract_share_url('https://example.com/video/123')

    def test_reads_video_id_from_supported_page_urls(self):
        self.assertEqual(video_id_from_url('https://www.douyin.com/video/123?foo=1'), '123')
        self.assertEqual(video_id_from_url('https://www.douyin.com/jingxuan/food?modal_id=456'), '456')
        self.assertEqual(video_id_from_url('https://www.douyin.com/jingxuan'), '')

    @patch('douyin_resolver.requests.get')
    def test_resolves_short_link_without_reading_body(self, get):
        response = Mock()
        response.url = 'https://www.iesdouyin.com/share/video/123/?foo=1'
        response.__enter__ = Mock(return_value=response)
        response.__exit__ = Mock(return_value=False)
        get.return_value = response
        self.assertEqual(resolve_video_page('https://v.douyin.com/abc/', 10), ('123', response.url))
        self.assertTrue(get.call_args.kwargs['stream'])
        response.raise_for_status.assert_called_once()

    @patch('douyin_resolver.requests.get')
    def test_fetches_mobile_detail_without_cookies_or_signatures(self, get):
        response = Mock()
        response.json.return_value = {'status_code': 0, 'aweme_detail': video()}
        get.return_value = response
        self.assertEqual(fetch_aweme('123', 10)['aweme_id'], '123')
        self.assertEqual(get.call_args.args[0], 'https://api.amemv.com/aweme/v1/aweme/detail/')
        self.assertEqual(get.call_args.kwargs['params']['aweme_id'], '123')
        self.assertNotIn('cookies', get.call_args.kwargs)

    def test_rejects_wrong_missing_or_image_only_detail(self):
        with self.assertRaises(ResolveError):
            parse_aweme_detail({'status_code': 0, 'aweme_detail': video('456')}, '123')
        with self.assertRaises(ResolveError):
            parse_aweme_detail({'status_code': 1}, '123')
        with self.assertRaises(ResolveError):
            format_result({'aweme_id': '123', 'images': []}, 'https://www.douyin.com/note/123')

    def test_formats_agent_ready_result(self):
        result = format_result(video(), 'https://www.douyin.com/video/123')
        self.assertEqual(result['direct_url'], 'https://cdn.example/target.mp4')
        self.assertEqual(result['title'], 'target')
        self.assertEqual(result['duration_seconds'], 13.77)
        self.assertEqual(result['request_headers']['Referer'], 'https://www.douyin.com/')

    def test_connector_lifecycle_needs_no_credentials(self):
        status_output = io.StringIO()
        with redirect_stdout(status_output):
            status_main()
        self.assertEqual(json.loads(status_output.getvalue())['status'], 'ready')
        unauth_output = io.StringIO()
        with redirect_stdout(unauth_output):
            unauth_main()
        self.assertEqual(json.loads(unauth_output.getvalue())['status'], 'success')


if __name__ == '__main__':
    unittest.main()
