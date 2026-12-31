import * as THREE from 'three';
import { OrbitControls } from 'three/addons/controls/OrbitControls.js';

(function () {
  'use strict';

  function readJsonScript(id, fallback) {
    var el = document.getElementById(id);
    if (!el) return fallback;
    try {
      return JSON.parse(el.textContent);
    } catch (e) {
      return fallback;
    }
  }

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
    }, 3200);
  }

  function escapeHtml(str) {
    return String(str || '')
      .replace(/&/g, '&amp;')
      .replace(/</g, '&lt;')
      .replace(/>/g, '&gt;')
      .replace(/"/g, '&quot;');
  }

  var catalogProducts = readJsonScript('catalog-products-data', []);
  var initialProduct = readJsonScript('initial-product-data', null);
  var initialProject = readJsonScript('project-data', null);

  var productsById = {};
  catalogProducts.forEach(function (p) { productsById[p.id] = p; });

  var SURFACE_LABELS = {
    floor: 'Пол',
    wall_back: 'Задняя стена',
    wall_left: 'Левая стена',
    wall_right: 'Правая стена',
    wall_front: 'Передняя стена'
  };

  var state = {
    projectId: initialProject ? initialProject.id : null,
    roomWidth: initialProject ? initialProject.room_width : 3.0,
    roomDepth: initialProject ? initialProject.room_depth : 2.5,
    roomHeight: initialProject ? initialProject.room_height : 2.7,
    selectedSurface: 'floor',
    selectedProductId: null,
    viewMode: '3d',
    surfaces: {
      floor: { product_id: null },
      wall_back: { product_id: null },
      wall_left: { product_id: null },
      wall_right: { product_id: null },
      wall_front: { product_id: null }
    },
    metrics: null,
    totalArea: 0,
    totalPrice: 0
  };

  if (initialProject && initialProject.config && initialProject.config.surfaces) {
    Object.keys(state.surfaces).forEach(function (key) {
      var src = initialProject.config.surfaces[key];
      if (src) state.surfaces[key] = { product_id: src.product_id || null };
    });
  }

  if (initialProduct) {
    state.selectedProductId = initialProduct.id;
    state.surfaces[state.selectedSurface] = { product_id: initialProduct.id };
  }

  var roomWidthInput = document.getElementById('room-width');
  var roomDepthInput = document.getElementById('room-depth');
  var roomHeightInput = document.getElementById('room-height');
  var surfaceTabs = document.querySelectorAll('[data-surface-tab]');
  var surfaceBadge = document.getElementById('surface-badge');
  var catalogList = document.getElementById('catalog-list');
  var tileSearch = document.getElementById('tile-search');
  var summaryTbody = document.getElementById('summary-tbody');
  var summaryTotalPrice = document.getElementById('summary-total-price');
  var savedProjectsList = document.getElementById('saved-projects-list');
  var projectNameInput = document.getElementById('project-name-input');

  roomWidthInput.value = state.roomWidth;
  roomDepthInput.value = state.roomDepth;
  roomHeightInput.value = state.roomHeight;

  // Three.js сцена
  var container = document.getElementById('canvas-container');
  var scene = new THREE.Scene();
  scene.background = new THREE.Color(0xf3f3f3);

  var camera = new THREE.PerspectiveCamera(45, 1, 0.05, 200);
  var renderer = new THREE.WebGLRenderer({ antialias: true });
  renderer.setPixelRatio(Math.min(window.devicePixelRatio, 2));
  renderer.setSize(container.clientWidth || 800, container.clientHeight || 560);
  renderer.domElement.style.touchAction = 'none';
  container.appendChild(renderer.domElement);

  var controls = new OrbitControls(camera, renderer.domElement);
  controls.enableDamping = true;
  controls.dampingFactor = 0.08;
  controls.maxPolarAngle = Math.PI / 2 - 0.03;
  controls.minDistance = 0.5;
  controls.maxDistance = 40;

  scene.add(new THREE.AmbientLight(0xffffff, 1.2));
  var dirLight = new THREE.DirectionalLight(0xffffff, 1.0);
  dirLight.position.set(6, 12, 8);
  scene.add(dirLight);

  var gridHelper = new THREE.GridHelper(30, 30, 0xcccccc, 0xe5e5e5);
  gridHelper.position.y = -0.002;
  scene.add(gridHelper);

  var roomGroup = new THREE.Group();
  scene.add(roomGroup);

  var surfacesMeshes = {};
  var selectionBox = null;
  var textureLoader = new THREE.TextureLoader();
  var textureCache = {};

  function createDefaultTileTexture(shade) {
    var canvas = document.createElement('canvas');
    canvas.width = 256;
    canvas.height = 256;
    var ctx = canvas.getContext('2d');
    ctx.fillStyle = shade === 'floor' ? '#e9e9e9' : '#efefef';
    ctx.fillRect(0, 0, 256, 256);
    ctx.strokeStyle = '#cfcfcf';
    ctx.lineWidth = 6;
    ctx.strokeRect(3, 3, 250, 250);
    ctx.strokeStyle = '#dadada';
    ctx.lineWidth = 4;
    ctx.beginPath();
    ctx.moveTo(128, 0); ctx.lineTo(128, 256);
    ctx.moveTo(0, 128); ctx.lineTo(256, 128);
    ctx.stroke();
    var tex = new THREE.CanvasTexture(canvas);
    tex.wrapS = THREE.RepeatWrapping;
    tex.wrapT = THREE.RepeatWrapping;
    tex.colorSpace = THREE.SRGBColorSpace;
    return tex;
  }

  function createFallbackProductTexture(label) {
    var canvas = document.createElement('canvas');
    canvas.width = 256;
    canvas.height = 256;
    var ctx = canvas.getContext('2d');
    ctx.fillStyle = '#dcdcdc';
    ctx.fillRect(0, 0, 256, 256);
    ctx.fillStyle = '#f7f7f7';
    for (var y = 0; y < 4; y++) {
      for (var x = 0; x < 4; x++) {
        if ((x + y) % 2 === 0) ctx.fillRect(x * 64 + 2, y * 64 + 2, 60, 60);
      }
    }
    ctx.strokeStyle = '#999';
    ctx.lineWidth = 2;
    ctx.strokeRect(2, 2, 252, 252);
    ctx.fillStyle = '#222';
    ctx.font = 'bold 22px sans-serif';
    ctx.textAlign = 'center';
    ctx.textBaseline = 'middle';
    ctx.fillText((label || 'PLITKA').slice(0, 12), 128, 128);
    var tex = new THREE.CanvasTexture(canvas);
    tex.wrapS = THREE.RepeatWrapping;
    tex.wrapT = THREE.RepeatWrapping;
    tex.colorSpace = THREE.SRGBColorSpace;
    return tex;
  }

  function getSurfaceDimensionsMeters(surfaceKey) {
    var w = state.roomWidth;
    var d = state.roomDepth;
    var h = state.roomHeight;
    if (surfaceKey === 'floor') return { width: w, height: d };
    if (surfaceKey === 'wall_back' || surfaceKey === 'wall_front') return { width: w, height: h };
    return { width: d, height: h };
  }

  function makeSurfaceMaterial(surfaceKey, product) {
    var tex;
    if (product) {
      var imgUrl = product.image_url || '';
      if (imgUrl) {
        if (!textureCache[imgUrl]) {
          textureCache[imgUrl] = textureLoader.load(imgUrl);
        }
        tex = textureCache[imgUrl].clone();
        tex.needsUpdate = true;
      } else {
        tex = createFallbackProductTexture(product.name);
      }
    } else {
      tex = createDefaultTileTexture(surfaceKey === 'floor' ? 'floor' : 'wall');
    }

    tex.wrapS = THREE.RepeatWrapping;
    tex.wrapT = THREE.RepeatWrapping;

    var dims = getSurfaceDimensionsMeters(surfaceKey);
    var tileW = product ? (product.tile_width_cm || 60) / 100 : 0.6;
    var tileH = product ? (product.tile_height_cm || 60) / 100 : 0.6;
    if (tileW <= 0) tileW = 0.6;
    if (tileH <= 0) tileH = 0.6;

    tex.repeat.set(Math.max(0.5, dims.width / tileW), Math.max(0.5, dims.height / tileH));
    tex.colorSpace = THREE.SRGBColorSpace;

    var isFront = surfaceKey === 'wall_front';
    return new THREE.MeshStandardMaterial({
      map: tex,
      roughness: 0.7,
      metalness: 0.02,
      side: THREE.DoubleSide,
      transparent: isFront,
      opacity: isFront ? 0.14 : 1.0,
      depthWrite: !isFront
    });
  }

  function updateSelectionBox() {
    if (selectionBox) {
      roomGroup.remove(selectionBox);
      selectionBox = null;
    }
    var mesh = surfacesMeshes[state.selectedSurface];
    if (!mesh) return;
    selectionBox = new THREE.BoxHelper(mesh, 0x111111);
    roomGroup.add(selectionBox);
  }

  function rebuildRoom() {
    while (roomGroup.children.length) {
      var child = roomGroup.children.pop();
      if (child.geometry) child.geometry.dispose();
      if (child.material) {
        if (Array.isArray(child.material)) child.material.forEach(function (m) { m.dispose(); });
        else child.material.dispose();
      }
    }
    surfacesMeshes = {};
    selectionBox = null;

    var w = state.roomWidth;
    var d = state.roomDepth;
    var h = state.roomHeight;

    function addSurface(key, geometry, pos, rot) {
      var prod = state.surfaces[key].product_id
        ? productsById[state.surfaces[key].product_id]
        : null;
      var material = makeSurfaceMaterial(key, prod);
      var mesh = new THREE.Mesh(geometry, material);
      mesh.position.set(pos.x, pos.y, pos.z);
      if (rot) mesh.rotation.set(rot.x, rot.y, rot.z);
      mesh.userData.surfaceKey = key;
      roomGroup.add(mesh);
      surfacesMeshes[key] = mesh;
    }

    addSurface('floor', new THREE.PlaneGeometry(w, d), { x: 0, y: 0, z: 0 }, { x: -Math.PI / 2, y: 0, z: 0 });
    addSurface('wall_back', new THREE.PlaneGeometry(w, h), { x: 0, y: h / 2, z: -d / 2 }, { x: 0, y: 0, z: 0 });
    addSurface('wall_front', new THREE.PlaneGeometry(w, h), { x: 0, y: h / 2, z: d / 2 }, { x: 0, y: Math.PI, z: 0 });
    addSurface('wall_left', new THREE.PlaneGeometry(d, h), { x: -w / 2, y: h / 2, z: 0 }, { x: 0, y: Math.PI / 2, z: 0 });
    addSurface('wall_right', new THREE.PlaneGeometry(d, h), { x: w / 2, y: h / 2, z: 0 }, { x: 0, y: -Math.PI / 2, z: 0 });

    var edges = new THREE.LineSegments(
      new THREE.EdgesGeometry(new THREE.BoxGeometry(w, h, d)),
      new THREE.LineBasicMaterial({ color: 0x222222, transparent: true, opacity: 0.25 })
    );
    edges.position.set(0, h / 2, 0);
    roomGroup.add(edges);

    updateSelectionBox();
    updateSurfaceTabsUI();
  }

  function setViewMode(mode) {
    state.viewMode = mode;
    var w = state.roomWidth;
    var d = state.roomDepth;
    var h = state.roomHeight;

    if (mode === '2d') {
      camera.up.set(0, 0, -1);
      camera.position.set(0, Math.max(w, d) * 2.2, 0);
      controls.target.set(0, 0, 0);
      controls.maxPolarAngle = Math.PI / 2;
    } else {
      camera.up.set(0, 1, 0);
      camera.position.set(w * 1.15, h * 1.35, d * 1.65);
      controls.target.set(0, h / 2, 0);
      controls.maxPolarAngle = Math.PI / 2 - 0.03;
    }
    controls.update();

    document.querySelectorAll('[data-view-mode]').forEach(function (btn) {
      btn.classList.toggle('active', btn.getAttribute('data-view-mode') === mode);
    });
  }

  function resizeRenderer() {
    var w = container.clientWidth;
    var h = container.clientHeight;
    if (!w || !h) return;
    camera.aspect = w / h;
    camera.updateProjectionMatrix();
    renderer.setSize(w, h);
  }
  window.addEventListener('resize', resizeRenderer);

  var raycaster = new THREE.Raycaster();
  var pointer = new THREE.Vector2();
  var pointerDownPos = { x: 0, y: 0 };

  renderer.domElement.addEventListener('pointerdown', function (e) {
    pointerDownPos.x = e.clientX;
    pointerDownPos.y = e.clientY;
  });

  renderer.domElement.addEventListener('pointerup', function (e) {
    var dx = e.clientX - pointerDownPos.x;
    var dy = e.clientY - pointerDownPos.y;
    if (Math.hypot(dx, dy) > 5) return;

    var rect = renderer.domElement.getBoundingClientRect();
    pointer.x = ((e.clientX - rect.left) / rect.width) * 2 - 1;
    pointer.y = -((e.clientY - rect.top) / rect.height) * 2 + 1;
    raycaster.setFromCamera(pointer, camera);

    var meshes = Object.keys(surfacesMeshes)
      .filter(function (key) { return key !== 'wall_front'; })
      .map(function (key) { return surfacesMeshes[key]; })
      .filter(Boolean);

    var intersects = raycaster.intersectObjects(meshes, false);
    if (intersects.length > 0) {
      var hit = intersects[0].object;
      var key = hit.userData.surfaceKey;
      if (key) selectSurface(key);
    }
  });

  function selectSurface(key) {
    state.selectedSurface = key;
    updateSurfaceTabsUI();
    updateSelectionBox();
  }

  function updateSurfaceTabsUI() {
    surfaceTabs.forEach(function (btn) {
      var key = btn.getAttribute('data-surface-tab');
      btn.classList.toggle('active', key === state.selectedSurface);
      btn.classList.toggle('has-product', !!(state.surfaces[key] && state.surfaces[key].product_id));
    });
    surfaceBadge.textContent = 'Поверхность: ' + (SURFACE_LABELS[state.selectedSurface] || state.selectedSurface);
  }

  function renderCatalogList(filterText) {
    var q = (filterText || '').trim().toLowerCase();
    catalogList.innerHTML = '';
    var list = catalogProducts.filter(function (p) {
      if (!q) return true;
      return (p.name || '').toLowerCase().includes(q) || (p.sku || '').toLowerCase().includes(q);
    });

    if (!list.length) {
      catalogList.innerHTML = '<div style="font-size:12px;color:#888;">Товары не найдены</div>';
      return;
    }

    list.slice(0, 100).forEach(function (p) {
      var btn = document.createElement('button');
      btn.type = 'button';
      btn.className = 'tile-item' + (state.selectedProductId === p.id ? ' selected' : '');
      btn.innerHTML =
        '<span class="tile-thumb">' +
          (p.image_url
            ? '<img src="' + p.image_url + '" alt="">'
            : '<span style="font-size:10px;color:#999;">3D</span>') +
        '</span>' +
        '<span class="tile-info">' +
          '<span class="tile-name">' + escapeHtml(p.name) + '</span>' +
          '<span class="tile-meta">' + escapeHtml(p.brand) + ' • ' +
            p.tile_width_cm + '×' + p.tile_height_cm + ' см</span>' +
        '</span>' +
        '<span class="tile-price">' + Math.round(p.price) + ' ₽</span>';

      btn.addEventListener('click', function () {
        applyProductToSelectedSurface(p);
      });
      catalogList.appendChild(btn);
    });
  }

  function applyProductToSelectedSurface(product) {
    state.selectedProductId = product.id;
    state.surfaces[state.selectedSurface] = { product_id: product.id };
    rebuildRoom();
    renderCatalogList(tileSearch.value);
    recalculate();
  }

  function clearSelectedSurface() {
    state.surfaces[state.selectedSurface] = { product_id: null };
    state.selectedProductId = null;
    rebuildRoom();
    renderCatalogList(tileSearch.value);
    recalculate();
  }

  async function recalculate() {
    var payload = {
      room_width: state.roomWidth,
      room_depth: state.roomDepth,
      room_height: state.roomHeight,
      surfaces: state.surfaces
    };
    try {
      var resp = await fetch('/designer/api/calculate/', {
        method: 'POST',
        credentials: 'same-origin',
        headers: {
          'Content-Type': 'application/json',
          'X-Requested-With': 'XMLHttpRequest',
          'X-CSRFToken': getCsrfToken()
        },
        body: JSON.stringify(payload)
      });
      var data = await resp.json();
      if (data.success) {
        state.metrics = data.surfaces;
        state.totalArea = data.total_area;
        state.totalPrice = data.total_price;
        renderSummary();
      }
    } catch (e) {
      // ignore
    }
  }

  function renderSummary() {
    if (!state.metrics) {
      summaryTbody.innerHTML = '<tr><td colspan="6" style="color:#888;">Выберите плитку для поверхностей</td></tr>';
      summaryTotalPrice.textContent = '0 ₽';
      return;
    }

    var rows = '';
    var hasAny = false;

    Object.keys(SURFACE_LABELS).forEach(function (key) {
      var m = state.metrics[key];
      if (!m || !m.product_id) return;
      hasAny = true;
      var p = productsById[m.product_id];
      var name = p ? p.name : ('Товар #' + m.product_id);
      rows +=
        '<tr>' +
          '<td>' + escapeHtml(m.surface_label) + '</td>' +
          '<td>' + escapeHtml(name) + '</td>' +
          '<td class="num">' + m.area_with_reserve_m2.toFixed(2) + '</td>' +
          '<td class="num">' + m.tiles_count + '</td>' +
          '<td class="num">' + Math.round(m.total_price).toLocaleString('ru-RU') + ' ₽</td>' +
          '<td><button type="button" class="planner-btn" style="padding:4px 7px;font-size:11px;" ' +
          'data-add-surface="' + key + '">В корзину</button></td>' +
        '</tr>';
    });

    if (!hasAny) {
      summaryTbody.innerHTML = '<tr><td colspan="6" style="color:#888;">Выберите плитку для поверхностей</td></tr>';
    } else {
      summaryTbody.innerHTML = rows;
    }

    summaryTotalPrice.textContent = Math.round(state.totalPrice).toLocaleString('ru-RU') + ' ₽';

    summaryTbody.querySelectorAll('[data-add-surface]').forEach(function (btn) {
      btn.addEventListener('click', function () {
        addSurfaceToCart(this.getAttribute('data-add-surface'));
      });
    });
  }

  async function addSurfaceToCart(surfaceKey) {
    if (!state.metrics || !state.metrics[surfaceKey]) return;
    var m = state.metrics[surfaceKey];
    if (!m.product_id || m.tiles_count <= 0) {
      showToast('Для этой поверхности не выбрана плитка');
      return;
    }
    var fd = new FormData();
    fd.append('quantity', String(m.tiles_count));
    try {
      var resp = await fetch('/cart/add/' + m.product_id + '/', {
        method: 'POST',
        credentials: 'same-origin',
        headers: {
          'X-Requested-With': 'XMLHttpRequest',
          'X-CSRFToken': getCsrfToken()
        },
        body: fd
      });
      var data = await resp.json();
      if (data && data.success) {
        showToast('Добавлено в корзину: ' + m.tiles_count + ' шт.');
        if (data.total_quantity !== undefined) {
          document.querySelectorAll('[data-cart-count]').forEach(function (el) {
            el.textContent = data.total_quantity;
            el.style.display = data.total_quantity > 0 ? '' : 'none';
          });
        }
      } else {
        showToast('Не удалось добавить товар');
      }
    } catch (e) {
      showToast('Ошибка соединения');
    }
  }

  async function addAllToCart() {
    if (!state.metrics) return;
    var keys = Object.keys(SURFACE_LABELS).filter(function (k) {
      var m = state.metrics[k];
      return m && m.product_id && m.tiles_count > 0;
    });
    if (!keys.length) {
      showToast('Сначала выберите плитку для поверхностей');
      return;
    }
    for (var i = 0; i < keys.length; i++) {
      await addSurfaceToCart(keys[i]);
    }
  }

  async function saveProject() {
    var payload = {
      id: state.projectId,
      name: (projectNameInput.value || 'Мой дизайн').trim(),
      room_width: state.roomWidth,
      room_depth: state.roomDepth,
      room_height: state.roomHeight,
      config: {
        surfaces: state.surfaces,
        view_mode: state.viewMode
      },
      total_area: state.totalArea,
      total_price: state.totalPrice
    };
    try {
      var resp = await fetch('/designer/api/projects/save/', {
        method: 'POST',
        credentials: 'same-origin',
        headers: {
          'Content-Type': 'application/json',
          'X-Requested-With': 'XMLHttpRequest',
          'X-CSRFToken': getCsrfToken()
        },
        body: JSON.stringify(payload)
      });
      var data = await resp.json();
      if (data.success) {
        state.projectId = data.project.id;
        showToast('Проект сохранён');
        loadProjectsList();
      } else {
        showToast(data.message || 'Ошибка сохранения');
      }
    } catch (e) {
      showToast('Ошибка соединения при сохранении');
    }
  }

  async function loadProjectsList() {
    try {
      var resp = await fetch('/designer/api/projects/', {
        credentials: 'same-origin',
        headers: { 'X-Requested-With': 'XMLHttpRequest' }
      });
      var data = await resp.json();
      if (!data.success || !data.projects.length) {
        savedProjectsList.innerHTML = '<div style="font-size:12px;color:#888;">Сохранённых проектов пока нет.</div>';
        return;
      }
      savedProjectsList.innerHTML = '';
      data.projects.forEach(function (p) {
        var div = document.createElement('div');
        div.className = 'saved-project-item';
        div.innerHTML =
          '<span><strong>' + escapeHtml(p.name) + '</strong><br>' +
          '<small>' + p.room_width + '×' + p.room_depth + '×' + p.room_height + ' м • ' +
          Math.round(p.total_price).toLocaleString('ru-RU') + ' ₽</small></span>' +
          '<button type="button" class="planner-btn" style="padding:4px 8px;font-size:11px;">Открыть</button>';

        div.querySelector('button').addEventListener('click', function (e) {
          e.stopPropagation();
          applyLoadedProject(p);
        });
        div.addEventListener('click', function () {
          applyLoadedProject(p);
        });
        savedProjectsList.appendChild(div);
      });
    } catch (e) {
      savedProjectsList.innerHTML = '<div style="font-size:12px;color:#888;">Не удалось загрузить проекты.</div>';
    }
  }

  function applyLoadedProject(p) {
    state.projectId = p.id;
    state.roomWidth = p.room_width;
    state.roomDepth = p.room_depth;
    state.roomHeight = p.room_height;
    roomWidthInput.value = p.room_width;
    roomDepthInput.value = p.room_depth;
    roomHeightInput.value = p.room_height;
    projectNameInput.value = p.name;

    if (p.config && p.config.surfaces) {
      Object.keys(state.surfaces).forEach(function (k) {
        var s = p.config.surfaces[k];
        state.surfaces[k] = { product_id: s && s.product_id ? s.product_id : null };
      });
    }
    rebuildRoom();
    recalculate();
    showToast('Проект «' + p.name + '» загружен');
  }

  // События
  roomWidthInput.addEventListener('change', function () {
    state.roomWidth = Math.max(1, parseFloat(this.value) || 3.0);
    this.value = state.roomWidth;
    rebuildRoom();
    recalculate();
  });
  roomDepthInput.addEventListener('change', function () {
    state.roomDepth = Math.max(1, parseFloat(this.value) || 2.5);
    this.value = state.roomDepth;
    rebuildRoom();
    recalculate();
  });
  roomHeightInput.addEventListener('change', function () {
    state.roomHeight = Math.max(1.5, parseFloat(this.value) || 2.7);
    this.value = state.roomHeight;
    rebuildRoom();
    recalculate();
  });

  surfaceTabs.forEach(function (btn) {
    btn.addEventListener('click', function () {
      selectSurface(this.getAttribute('data-surface-tab'));
    });
  });

  tileSearch.addEventListener('input', function () {
    renderCatalogList(this.value);
  });

  document.querySelectorAll('[data-view-mode]').forEach(function (btn) {
    btn.addEventListener('click', function () {
      setViewMode(this.getAttribute('data-view-mode'));
    });
  });

  document.getElementById('btn-clear-surface').addEventListener('click', clearSelectedSurface);
  document.getElementById('btn-add-all-to-cart').addEventListener('click', addAllToCart);
  document.getElementById('btn-recalculate').addEventListener('click', recalculate);
  document.getElementById('btn-save-project').addEventListener('click', saveProject);
  document.getElementById('btn-load-projects').addEventListener('click', loadProjectsList);

  // Инициализация
  rebuildRoom();
  renderCatalogList('');
  renderSummary();
  recalculate();

  function animate() {
    requestAnimationFrame(animate);
    if (selectionBox) selectionBox.update();
    controls.update();
    renderer.render(scene, camera);
  }
  resizeRenderer();
  animate();
})();