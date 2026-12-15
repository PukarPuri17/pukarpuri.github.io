// Progressive enhancement only: every project, link and skill works without this file.
const all = (s, root = document) => [...root.querySelectorAll(s)];
const one = s => document.querySelector(s);
const press = (buttons, on) => buttons.forEach(b => b.setAttribute('aria-pressed', b === on));

// Entrance: the floodlight switch
const lights = one('.switch');
if (lights) {
  lights.hidden = false;
  lights.onclick = () => {
    const on = lights.getAttribute('aria-pressed') !== 'true';
    lights.setAttribute('aria-pressed', on);
    one('.entrance').classList.toggle('dark', !on);
  };
}

// Work: pick a project on the pitch, or a role
const pitch = one('.pitch');
if (pitch) {
  const men = all('.man'), panels = all('.panel'), svg = one('.passes'), game = one('.game');
  const man = slug => men.find(m => m.dataset.slug === slug);
  let current = men.find(m => '#p-' + m.dataset.slug === location.hash) || man(panels[0].id.slice(2));

  const centre = m => {
    const p = pitch.getBoundingClientRect(), b = m.firstElementChild.getBoundingClientRect();
    return [b.x + b.width / 2 - p.x, b.y + b.height / 2 - p.y];
  };
  const draw = () => {
    const [x, y] = centre(current);
    svg.innerHTML = current.dataset.passes.split(' ').filter(Boolean).map(s => {
      const [a, b] = centre(man(s));
      return `<line pathLength="1" x1="${x}" y1="${y}" x2="${a}" y2="${b}"/>`;
    }).join('');
  };
  const show = m => {
    current = m;
    const near = m.dataset.passes.split(' ');
    men.forEach(o => {
      o === m ? o.setAttribute('aria-current', 'true') : o.removeAttribute('aria-current');
      o.classList.toggle('near', near.includes(o.dataset.slug));
    });
    panels.forEach(p => p.classList.toggle('on', p.id === 'p-' + m.dataset.slug));
    draw();
  };
  const pick = m => {
    show(m);
    const panel = one('.panel.on');
    one('#work [role=status]').textContent = 'Showing ' + panel.querySelector('h3').textContent;
    if (innerWidth < 832) panel.scrollIntoView({ block: 'nearest', behavior: matchMedia('(prefers-reduced-motion: reduce)').matches ? 'auto' : 'smooth' });
  };

  game.classList.add('live');
  show(current);
  new ResizeObserver(draw).observe(pitch);
  game.addEventListener('click', e => {
    const a = e.target.closest('a[href^="#p-"]');
    if (!a) return;
    e.preventDefault();
    pick(man(a.hash.slice(3)));
  });

  const chips = all('.chip');
  one('.chips').hidden = false;
  chips.forEach(c => c.onclick = () => {
    press(chips, c);
    const fits = m => !c.dataset.role || m.dataset.roles.split(' ').includes(c.dataset.role);
    men.forEach(m => m.classList.toggle('benched', !fits(m)));
    if (!fits(current)) show(men.find(fits));
    one('#work [role=status]').textContent = `${men.filter(fits).length} projects for ${c.textContent}`;
  });
}

// Skills: pick one and the projects that use it light up
const seats = all('button.seat'), say = one('.tiles-say');
seats.forEach(s => s.onclick = () => {
  const on = s.getAttribute('aria-pressed') !== 'true';
  press(seats, on ? s : null);
  const used = on ? s.dataset.in.split(' ') : [];
  one('.tiles').classList.toggle('picking', on);
  all('.tiles li').forEach(li => li.classList.toggle('lit', used.includes(li.dataset.slug)));
  say.textContent = on ? `${s.textContent}: ${used.length} ${used.length === 1 ? 'project' : 'projects'}` : 'Pick a skill to see where I used it.';
});
