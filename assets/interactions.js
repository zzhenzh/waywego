(() => {
  const menu = document.querySelector('#menu');
  const toc = document.querySelector('#toc');
  const backTop = document.querySelector('#back-top');
  const cover = document.querySelector('#cover');
  const mobile = matchMedia('(max-width:780px)');
  const anchors = [...toc.querySelectorAll('a')];
  const chapters = anchors.map(anchor => document.getElementById(anchor.hash.slice(1)));
  const closeMenu = () => {
    menu.setAttribute('aria-expanded', 'false');
    toc.hidden = mobile.matches;
  };
  const setupMenu = () => {
    menu.hidden = !mobile.matches;
    closeMenu();
  };
  menu.addEventListener('click', () => {
    toc.hidden = !toc.hidden;
    menu.setAttribute('aria-expanded', String(!toc.hidden));
  });
  mobile.addEventListener('change', setupMenu);
  setupMenu();

  anchors.forEach(anchor => anchor.addEventListener('click', () => {
    if (mobile.matches) closeMenu();
  }));

  let scheduled = false;
  function selectChapter() {
    const threshold = mobile.matches ? 130 : 100;
    let active = -1;
    chapters.forEach((chapter, index) => {
      if (chapter.getBoundingClientRect().top <= threshold) active = index;
    });
    if (active >= 0 && window.scrollY + window.innerHeight >= document.documentElement.scrollHeight - 2) {
      active = chapters.length - 1;
    }
    anchors.forEach((anchor, index) => {
      if (index === active) anchor.setAttribute('aria-current', 'location');
      else anchor.removeAttribute('aria-current');
    });
    backTop.hidden = cover.getBoundingClientRect().bottom > 80;
    scheduled = false;
  }
  function trackChapter() {
    if (!scheduled) {
      scheduled = true;
      requestAnimationFrame(selectChapter);
    }
  }
  window.addEventListener('scroll', trackChapter, {passive:true});
  window.addEventListener('resize', trackChapter);
  selectChapter();

  const tabs = [...document.querySelectorAll('.tabs button')];
  const panels = tabs.map(tab => document.getElementById(tab.getAttribute('aria-controls')));
  function selectDay(index, focus) {
    tabs.forEach((tab, i) => {
      const current = i === index;
      tab.setAttribute('aria-selected', String(current));
      tab.tabIndex = current ? 0 : -1;
      panels[i].hidden = !current;
    });
    if (focus) tabs[index].focus();
  }
  tabs.forEach((tab, index) => {
    tab.addEventListener('click', () => selectDay(index, false));
    tab.addEventListener('keydown', event => {
      const target = {ArrowRight:index + 1, ArrowLeft:index - 1, Home:0, End:tabs.length - 1}[event.key];
      if (target === undefined) return;
      event.preventDefault();
      selectDay((target + tabs.length) % tabs.length, true);
    });
  });
  if (tabs.length) {
    tabs[0].parentElement.hidden = false;
    selectDay(0, false);
  }

  const boxes = [...document.querySelectorAll('#packing input')];
  const progress = document.querySelector('#progress');
  const count = document.querySelector('#packing-count');
  const key = 'waywego:packing:' + document.body.dataset.trip;
  let saved = new Set();
  try {
    const value = JSON.parse(localStorage.getItem(key) || '[]');
    if (Array.isArray(value)) saved = new Set(value);
  } catch {}
  function updatePacking(write) {
    const checked = boxes.filter(box => box.checked).map(box => box.value);
    progress.value = checked.length;
    count.textContent = `${checked.length} / ${boxes.length} 已完成`;
    if (write) {
      try {
        localStorage.setItem(key, JSON.stringify(checked));
      } catch {
        document.querySelector('#storage-note').hidden = false;
      }
    }
  }
  boxes.forEach(box => {
    box.checked = saved.has(box.value);
    box.addEventListener('change', () => updatePacking(true));
  });
  updatePacking(false);

  const print = document.querySelector('#print');
  print.hidden = false;
  print.addEventListener('click', () => window.print());
  let closed = [];
  window.addEventListener('beforeprint', () => {
    closed = [...document.querySelectorAll('details:not([open])')];
    closed.forEach(detail => detail.open = true);
  });
  window.addEventListener('afterprint', () => {
    closed.forEach(detail => detail.open = false);
    closed = [];
  });
})();
