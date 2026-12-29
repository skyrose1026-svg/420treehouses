const toggle = document.querySelector('header button');
const header = toggle.closest('header');
toggle.hidden = false;

function setOpen(open) {
  toggle.setAttribute('aria-expanded', String(open));
  toggle.setAttribute('aria-label', open ? 'Close menu' : 'Menu');
  toggle.querySelector('path').setAttribute('d', open ? 'M4 4l16 16M4 20L20 4' : 'M1 8h22M1 16h22');
}

toggle.addEventListener('click', () => setOpen(toggle.getAttribute('aria-expanded') !== 'true'));
document.addEventListener('click', event => {
  if (!toggle.contains(event.target)) setOpen(false);
});
document.addEventListener('keydown', event => {
  if (event.key === 'Escape' && toggle.getAttribute('aria-expanded') === 'true') {
    setOpen(false);
    toggle.focus();
  }
});
header.addEventListener('focusout', event => {
  if (!header.contains(event.relatedTarget)) setOpen(false);
});

const gallery = document.querySelector('dialog');
if (gallery && gallery.showModal) {
  const tiles = [...document.querySelectorAll('.tiles a')];
  const photo = gallery.querySelector('img');
  let index = 0;

  function display(position) {
    index = (position + tiles.length) % tiles.length;
    photo.src = tiles[index].href;
    photo.alt = tiles[index].querySelector('img').alt;
    gallery.querySelector('span').textContent = (index + 1) + ' / ' + tiles.length;
  }

  tiles.forEach((tile, i) => tile.addEventListener('click', event => {
    event.preventDefault();
    tile.focus({preventScroll: true});
    display(i);
    gallery.showModal();
  }));
  gallery.querySelector('.close').onclick = () => gallery.close();
  gallery.querySelector('.prev').onclick = () => display(index - 1);
  gallery.querySelector('.next').onclick = () => display(index + 1);
  gallery.addEventListener('keydown', event => {
    if (event.key === 'ArrowRight') display(index + 1);
    if (event.key === 'ArrowLeft') display(index - 1);
  });
}

// A fresh dialog owns one playback session. Detached videos cannot update its successor.
function openTour(origin) {
  const media = origin.dataset;
  const mobile = matchMedia('(max-width:880px)').matches;
  const y = window.scrollY;
  const modal = document.createElement('dialog');
  modal.className = 'tour';
  modal.setAttribute('aria-labelledby', 'tour-name');
  modal.innerHTML = `
    <section class="screen">
      <div class="bar"><h2 id="tour-name"></h2><button autofocus>Close ×</button></div>
      <div class="stage"></div>
      <p role="status"></p>
      <div class="tools">
        <button class="replay">Replay</button>
        <button class="switch"></button>
        <a hidden>View photos</a>
      </div>
    </section>`;
  const find = selector => modal.querySelector(selector);
  const screen = find('.screen');
  const stage = find('.stage');
  const mode = find('.switch');
  const message = find('p');
  const replay = find('.replay');
  const photos = find('a');
  photos.href = media.photos;
  find('h2').textContent = media.room;
  mode.hidden = !mobile;
  let video;
  let portrait = mobile;
  let fraction = 0;
  let playing = false;
  let closed = false;

  function release() {
    if (!video) return;
    const old = video;
    video = null;
    old.pause();
    old.removeAttribute('src');
    old.load();
    old.remove();
  }

  function exitScreen() {
    if (document.fullscreenElement === screen) document.exitFullscreen().catch(() => {});
  }

  function close() {
    if (closed || !modal.isConnected) return;
    closed = true;
    release();
    exitScreen();
    modal.close();
    modal.remove();
    origin.focus({preventScroll:true});
    window.scrollTo({top:y, behavior:'instant'});
    window.removeEventListener('pagehide', close);
  }

  function loadVariant(play) {
    if (video?.duration) fraction = video.currentTime / video.duration;
    release();
    const source = portrait ? media.mobile : media.fullscreen;
    mode.textContent = portrait ? 'Fullscreen / Cinematic View' : 'Return to portrait';
    screen.classList.toggle('cinema', mobile && !portrait);
    photos.hidden = true;
    message.textContent = '';
    replay.textContent = 'Replay';
    const next = document.createElement('video');
    video = next;
    next.controls = true;
    next.playsInline = true;
    next.muted = true;
    next.poster = source + '-poster.jpg';
    next.setAttribute('aria-label', media.room + ' silent walkthrough');
    next.onloadedmetadata = () => {
      if (video === next && fraction > 0 && fraction < 1) {
        next.currentTime = Math.min(fraction * next.duration, Math.max(0, next.duration - 0.25));
      }
    };
    next.onplay = () => { if (video === next) playing = true; };
    next.onpause = () => { if (video === next && !next.ended) playing = false; };
    next.onended = () => { if (video === next) playing = false; };
    next.onerror = () => {
      if (video !== next) return;
      message.textContent = 'The walkthrough is unavailable. Try again or explore the photos.';
      photos.hidden = false;
      replay.textContent = 'Retry';
    };
    stage.append(next);
    next.src = source + '.mp4';
    if (play) next.play().catch(() => {
      if (video === next) message.textContent = 'Press Play in the video controls to begin the walkthrough.';
    });
  }

  mode.onclick = () => {
    const shouldResume = playing;
    portrait = !portrait;
    loadVariant(shouldResume);
    if (portrait) exitScreen();
    else if (screen.requestFullscreen) screen.requestFullscreen().catch(() => {});
  };
  replay.onclick = () => {
    if (video.error) { loadVariant(true); return; }
    if (video.ended) { loadVariant(true); return; }
    video.currentTime = 0;
    video.play().catch(() => {});
  };
  find('.bar button').onclick = close;
  modal.oncancel = event => { event.preventDefault(); close(); };
  modal.onclose = close;
  photos.onclick = event => {
    event.preventDefault();
    const url = photos.href;
    close();
    location.href = url;
  };
  window.addEventListener('pagehide', close);
  document.body.append(modal);
  modal.showModal();
  loadVariant(false);
}

if (typeof HTMLDialogElement !== 'undefined' && HTMLDialogElement.prototype.showModal) {
  document.querySelectorAll('.watch').forEach(button => {
    button.hidden = false;
    button.onclick = () => openTour(button);
  });
}
