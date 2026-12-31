/* Профи Плитка — мобильное меню и сворачиваемые панели */
(function () {
  'use strict';

  var drawer = document.getElementById('mobile-drawer');
  var overlay = document.getElementById('mobile-drawer-overlay');
  var openBtn = document.getElementById('mobile-menu-open');
  var closeBtn = document.getElementById('mobile-menu-close');

  function openDrawer() {
    if (!drawer || !overlay) return;
    drawer.classList.add('is-open');
    overlay.classList.add('is-open');
    drawer.setAttribute('aria-hidden', 'false');
    document.body.classList.add('drawer-open');
  }

  function closeDrawer() {
    if (!drawer || !overlay) return;
    drawer.classList.remove('is-open');
    overlay.classList.remove('is-open');
    drawer.setAttribute('aria-hidden', 'true');
    document.body.classList.remove('drawer-open');
  }

  if (openBtn) openBtn.addEventListener('click', openDrawer);
  if (closeBtn) closeBtn.addEventListener('click', closeDrawer);
  if (overlay) overlay.addEventListener('click', closeDrawer);

  document.addEventListener('keydown', function (e) {
    if (e.key === 'Escape') closeDrawer();
  });

  // Универсальный сворачиватель для фильтров каталога и панели 3D-дизайнера
  document.addEventListener('click', function (e) {
    var toggle = e.target.closest('[data-collapse-target]');
    if (!toggle) return;
    e.preventDefault();
    var selector = toggle.getAttribute('data-collapse-target');
    var target = document.querySelector(selector);
    if (!target) return;
    var isOpen = target.classList.toggle('is-open');
    toggle.classList.toggle('is-active', isOpen);
  });

  // Закрываем мобильное меню при клике по ссылке
  if (drawer) {
    drawer.querySelectorAll('a').forEach(function (link) {
      link.addEventListener('click', function () {
        setTimeout(closeDrawer, 50);
      });
    });
  }
})();