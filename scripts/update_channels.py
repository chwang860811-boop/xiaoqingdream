#!/usr/bin/env python3
"""Manually refresh verified public feed metadata without clearing archives."""
import json
import re
import urllib.request
import xml.etree.ElementTree as ET
from pathlib import Path
from datetime import datetime, timezone
NS = {'a': 'http://www.w3.org/2005/Atom', 'yt': 'http://www.youtube.com/xml/schemas/2015'}

def verified_entries(xml, expected):
    root = ET.fromstring(xml)
    feed_id = root.findtext('yt:channelId', namespaces=NS)
    owner = root.findtext('a:author/a:uri', namespaces=NS)
    if feed_id not in (expected, expected[2:]) or owner != 'https://www.youtube.com/channel/' + expected:
        raise ValueError('Feed belongs to a different channel')
    entries = []
    for entry in root.findall('a:entry', NS):
        vid = entry.findtext('yt:videoId', namespaces=NS)
        title = entry.findtext('a:title', namespaces=NS)
        published = entry.findtext('a:published', namespaces=NS)
        if not re.fullmatch(r'[A-Za-z0-9_-]{11}', vid or '') or not title or not published:
            raise ValueError('Incomplete public metadata')
        datetime.fromisoformat(published.replace('Z', '+00:00'))
        entries.append({'id': vid, 'title': title, 'published': published})
    return entries

def main():
    path = Path('data/channels.json')
    data = json.loads(path.read_text(encoding='utf-8'))
    changed = False
    for key, channel in data['channels'].items():
        expected = channel.get('channelId', '')
        if not re.fullmatch(r'UC[A-Za-z0-9_-]{22}', expected):
            print(key, 'missing a verified channel ID; preserved')
            continue
        try:
            request = urllib.request.Request('https://www.youtube.com/feeds/videos.xml?channel_id=' + expected)
            with urllib.request.urlopen(request, timeout=25) as response:
                entries = verified_entries(response.read(), expected)
            if not entries:
                print(key, 'empty public feed; preserved')
                continue
            existing = {v['id']: dict(v) for v in channel.get('latest', [])}
            for entry in entries:
                existing[entry['id']] = {**existing.get(entry['id'], {'kind': 'unknown'}), **entry}
            def stamp(video):
                value = video.get('published')
                return datetime.fromisoformat(value.replace('Z', '+00:00')).timestamp() if value else 0
            merged = sorted(existing.values(), key=stamp, reverse=True)
            if merged != channel.get('latest', []):
                channel['latest'] = merged
                changed = True
            print(key, 'verified feed entries:', len(entries))
        except Exception as exc:
            print(key, 'source unavailable; preserved:', exc)
    if changed:
        data['lastSyncedAt'] = datetime.now(timezone.utc).isoformat()
        path.write_text(json.dumps(data, ensure_ascii=False, indent=2) + '\n', encoding='utf-8')

if __name__ == '__main__':
    main()
