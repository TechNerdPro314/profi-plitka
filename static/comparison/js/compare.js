(function () {
  'use strict';

  function getCsrfToken() {
    var meta = document.querySelector('meta[name="csrf-token"]');
    if (meta) return meta.getAttribute('content');
    var match = document.cookie.match(/csrftoken=([^;]+)/);
    return match ? match[1] : '';
  }

  function showToast(message) {
    var container = document.querySelector('.toast-container');
    if (!container) {
      container = document.createElement('div');
      container.className = 'toast-container';
      document.body.appendChild(container);
    }
    var toast = document.createElement('div');
    toast.className = 'mm-toast';
    toast.textContent = message;
    container.appendChild(toast);
    setTimeout(function () {
      toast.style.opacity = '0';
      toast.style.transition = 'opacity 0.3s';
      setTimeout(function () { toast.remove(); }, 300);
    }, 2800);
  }

  function updateGlobalCompareBadge(count) {
    // В шапке счётчик сравнения показывается в .header-icon-link для сравнения
    var compareLink = document.querySelector('a[href*="/comparison/"]');
    if (!compareLink) return;
    var badge = compareLink.querySelector('.badge-count');
    if (count > 0) {
      if (!badge) {
        badge = document.createElement('span');
        badge.className = 'badge-count';
        compareLink.appendChild(badge);
      }
      badge.textContent = count;
      badge.style.display = '';
    } else if (badge) {
      badge.remove();
    }
  }

  // 1. Переключатель "Только различия"
  var diffToggle = document.getElementById('only-diff-toggle');
  var compareTable = document.getElementById('compare-table');
  if (diffToggle && compareTable) {
    diffToggle.addEventListener('change', function () {
      compareTable.classList.toggle('hide-same-rows', this.checked);
    });
  }

  // 2. AJAX-удаление товара из таблицы
  async function removeProductColumn(productId, url) {
    if (!productId || !url) return;
    try {
      var resp = await fetch(url, {
        method: 'POST',
        credentials: 'same-origin',
        headers: {
          'X-Requested-With': 'XMLHttpRequest',
          'X-CSRFToken': getCsrfToken()
        }
      });
      var data = await resp.json();
      if (!data.success) return;

      if (data.is_empty) {
        window.location.reload();
        return;
      }

      // Удаляем все ячейки и заголовки этого товара
      document.querySelectorAll('[data-product-col="' + productId + '"]').forEach(function (el) {
        el.remove();
      });

      // Обновляем счётчик
      var countLabel = document.getElementById('compare-count-label');
      if (countLabel) countLabel.textContent = data.comparison_count;
      updateGlobalCompareBadge(data.comparison_count);
      showToast('Товар удалён из сравнения');
    } catch (e) {
      showToast('Не удалось удалить товар');
    }
  }

  // Делегирование: кнопки "Удалить" в футере
  document.addEventListener('click', function (e) {
    var removeBtn = e.target.closest('[data-remove-compare]');
    if (removeBtn) {
      e.preventDefault();
      var pid = removeBtn.getAttribute('data-remove-compare');
      var url = removeBtn.getAttribute('data-url');
      removeProductColumn(pid, url);
      return;
    }
  });

  // 3. Перехват формы "Убрать из сравнения" в шапке колонки (если JS доступен)
  document.addEventListener('submit', function (e) {
    var form = e.target.closest('[data-remove-compare-form]');
    if (!form) return;
    e.preventDefault();
    var pid = form.getAttribute('data-remove-compare-form');
    var url = form.getAttribute('action');
    removeProductColumn(pid, url);
  });

  // 4. Очистить всё сравнение (AJAX)
  var clearBtn = document.getElementById('btn-clear-compare');
  if (clearBtn) {
    clearBtn.addEventListener('click', async function () {
      var url = this.getAttribute('data-url');
      if (!url) return;
      this.disabled = true;
      try {
        var resp = await fetch(url, {
          method: 'POST',
          credentials: 'same-origin',
          headers: {
            'X-Requested-With': 'XMLHttpRequest',
            'X-CSRFToken': getCsrfToken()
          }
        });
        var data = await resp.json();
        if (data.success) {
          updateGlobalCompareBadge(0);
          window.location.reload();
        }
      } catch (e) {
        this.disabled = false;
        showToast('Ошибка при очистке сравнения');
      }
    });
  }
})();