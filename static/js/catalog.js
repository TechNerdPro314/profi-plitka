(function () {
  'use strict';

  var activeFilters = document.getElementById('active-filters');
  if (activeFilters) {
    activeFilters.addEventListener('click', function (e) {
      var link = e.target.closest('a[data-remove-param]');
      if (!link) return;
      e.preventDefault();

      var params = new URLSearchParams(window.location.search);
      var param = link.getAttribute('data-remove-param');
      var value = link.getAttribute('data-remove-value');
      var param2 = link.getAttribute('data-remove-param2');

      if (value) {
        var remaining = params.getAll(param).filter(function (v) { return v !== value; });
        params.delete(param);
        remaining.forEach(function (v) { params.append(param, v); });
      } else {
        params.delete(param);
      }
      if (param2) params.delete(param2);
      params.delete('page');

      window.location.search = params.toString();
    });
  }
})();