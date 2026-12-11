(() => {
  const valid = id => /^[A-Za-z0-9_-]{11}$/.test(id || '');
  const node = (tag, cls, value) => {
    const n = document.createElement(tag);
    if (cls) n.className = cls;
    if (value) n.textContent = value;
    return n;
  };
  fetch('data/channels.json', {cache: 'no-store'})
    .then(response => { if (!response.ok) throw new Error('Unavailable catalog'); return response.json(); })
    .then(data => {
      document.querySelectorAll('[data-channel]').forEach(section => {
        const channel = data.channels?.[section.dataset.channel];
        const grid = section.querySelector('[data-recommendations]');
        if (!channel || !grid) return;
        const seen = new Set();
        const videos = [...(channel.featured || []), ...(channel.latest || [])]
          .filter(video => {
            if (!valid(video.id) || seen.has(video.id)) return false;
            seen.add(video.id); return true;
          });
        grid.replaceChildren();
        section.querySelector('.channel-expand')?.remove();
        if (!videos.length) {
          grid.append(node('p', 'notice', channel.emptyMessage || '目前未取得可核對的公開影片，請前往官方頻道查看。'));
          return;
        }
        videos.forEach((video, index) => {
          const tile = node('a', 'video-tile');
          tile.href = 'https://www.youtube.com/watch?v=' + video.id;
          tile.target = '_blank'; tile.rel = 'noopener';
          const img = node('img');
          img.src = 'https://i.ytimg.com/vi/' + video.id + '/hqdefault.jpg';
          img.alt = video.title || '官方作品'; img.loading = 'lazy'; img.width = 480; img.height = 270;
          const label = video.kind === 'release' ? '官方發行音樂・YouTube 音軌'
            : video.kind === 'short' ? 'Shorts 短片'
            : /KTV/.test(video.title) ? 'KTV 動態歌詞版' : '官方影片';
          tile.append(img, node('h4', '', video.title), node('p', '', label));
          if (index >= 9) tile.style.display = 'none';
          grid.append(tile);
        });
        if (videos.length <= 9) return;
        const button = node('button', 'btn channel-expand', '顯示全部 ' + videos.length + ' 支作品');
        button.type = 'button'; button.style.marginTop = '24px';
        button.setAttribute('aria-expanded', 'false');
        button.addEventListener('click', () => {
          const expanded = button.getAttribute('aria-expanded') !== 'true';
          [...grid.children].forEach((tile, index) => { tile.style.display = expanded || index < 9 ? '' : 'none'; });
          button.setAttribute('aria-expanded', String(expanded));
          button.textContent = expanded ? '收合作品清單' : '顯示全部 ' + videos.length + ' 支作品';
        });
        section.append(button);
      });
    }).catch(() => { /* The complete static catalog remains available. */ });
})();
