(function () {
  'use strict';

  function getCsrfToken() {
    var meta = document.querySelector('meta[name="csrf-token"]');
    if (meta) return meta.getAttribute('content');
    var match = document.cookie.match(/csrftoken=([^;]+)/);
    return match ? match[1] : '';
  }

  function updateCartBadge(count) {
    document.querySelectorAll('[data-cart-count]').forEach(function (el) {
      el.textContent = count;
      el.style.display = count > 0 ? '' : 'none';
    });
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
    }, 3000);
  }

  async function cartRequest(url, options) {
    var resp = await fetch(url, Object.assign({
      credentials: 'same-origin',
      headers: {
        'X-Requested-With': 'XMLHttpRequest',
        'X-CSRFToken': getCsrfToken()
      }
    }, options));
    if (!resp.ok) throw new Error('Request failed: ' + resp.status);
    return resp.json();
  }

  window.MegaMart = window.MegaMart || {};

  window.MegaMart.addToCart = async function (productId, quantity) {
    quantity = Math.max(1, parseInt(quantity || 1, 10));
    var fd = new FormData();
    fd.append('quantity', quantity);
    try {
      var data = await cartRequest('/cart/add/' + productId + '/', { method: 'POST', body: fd });
      updateCartBadge(data.total_quantity);
      showToast(data.message || 'Товар добавлен в корзину');
    } catch (e) {
      showToast('Не удалось добавить товар');
    }
  };

  window.MegaMart.quickOrder = function (productId) {
    window.location.href = '/cart/quick-order/' + productId + '/';
  };

  document.addEventListener('click', function (e) {
    var addBtn = e.target.closest('[data-add-to-cart]');
    if (addBtn) {
      e.preventDefault();
      var id = addBtn.getAttribute('data-add-to-cart');
      var wrap = addBtn.closest('[data-product-actions]');
      var qtyInput = wrap ? wrap.querySelector('[data-qty-input]') : null;
      var qty = qtyInput ? qtyInput.value : 1;
      addBtn.disabled = true;
      window.MegaMart.addToCart(id, qty).finally(function () { addBtn.disabled = false; });
      return;
    }

    var quickBtn = e.target.closest('[data-quick-order]');
    if (quickBtn) {
      e.preventDefault();
      window.MegaMart.quickOrder(quickBtn.getAttribute('data-quick-order'));
      return;
    }

    var threeDBtn = e.target.closest('[data-open-3d]');
    if (threeDBtn) {
      e.preventDefault();
      var pid = threeDBtn.getAttribute('data-open-3d');
      window.location.href = '/designer/?product_id=' + encodeURIComponent(pid);
      return;
    }

    var qtyMinus = e.target.closest('[data-qty-minus]');
    if (qtyMinus) {
      var input = qtyMinus.closest('.qty-control').querySelector('[data-qty-input]');
      if (input) input.value = Math.max(1, parseInt(input.value, 10) - 1);
      return;
    }

    var qtyPlus = e.target.closest('[data-qty-plus]');
    if (qtyPlus) {
      var input2 = qtyPlus.closest('.qty-control').querySelector('[data-qty-input]');
      if (input2) input2.value = Math.min(9999, parseInt(input2.value, 10) + 1);
      return;
    }
  });
})();