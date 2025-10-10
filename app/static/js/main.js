// Placeholder for future interactive features (AJAX cart, dark mode toggle, etc.)

(function(){
  const toastContainer = document.getElementById('toast-container');
  const cartCountEl = document.getElementById('cart-count');
  const cartItemsEl = document.getElementById('cart-items');
  const cartTotalEl = document.getElementById('cart-total');

  function showToast(message, type='info'){
    if(!toastContainer) return;
    const wrapper = document.createElement('div');
    wrapper.className = `toast align-items-center text-bg-${type} border-0`;
    wrapper.setAttribute('role','alert');
    wrapper.setAttribute('aria-live','assertive');
    wrapper.setAttribute('aria-atomic','true');
    wrapper.innerHTML = `
      <div class="d-flex">
        <div class="toast-body">${message}</div>
        <button type="button" class="btn-close btn-close-white me-2 m-auto" data-bs-dismiss="toast" aria-label="Close"></button>
      </div>`;
    toastContainer.appendChild(wrapper);
    const t = new bootstrap.Toast(wrapper, { delay: 2200 });
    t.show();
    wrapper.addEventListener('hidden.bs.toast', ()=> wrapper.remove());
  }
  // Expose globally for inline scripts
  window.showToast = showToast;

  async function api(path, options={}){
    const res = await fetch(path, Object.assign({
      headers: { 'Content-Type': 'application/json' },
      credentials: 'same-origin'
    }, options));
    if(res.status === 401){
      window.location.href = '/login?next=' + encodeURIComponent(window.location.pathname + window.location.search);
      throw new Error('Unauthorized');
    }
    const data = await res.json().catch(()=> ({}));
    if(!res.ok){
      const msg = (data && (data.error || data.message)) || `Error ${res.status}`;
      showToast(msg, 'danger');
      throw new Error(msg);
    }
    return data;
  }

  function updateCartCount(count){
    if(cartCountEl){ cartCountEl.textContent = count; }
  }

  async function renderCartDrawer(){
    if(!cartItemsEl || !cartTotalEl) return;
    // skeleton
    cartItemsEl.innerHTML = '<div class="skeleton" style="height:64px"></div><div class="skeleton mt-2" style="height:64px"></div>';
    const cart = await api('/api/cart');
    const entries = Object.entries(cart || {});
    let total = 0;
    cartItemsEl.innerHTML = '';
    for(const [pid, qty] of entries){
      try{
        const p = await api(`/api/products/${pid}`);
        const subtotal = p.price * qty;
        total += subtotal;
        const item = document.createElement('div');
        item.className = 'item';
        item.innerHTML = `
          <img class="thumb" src="${p.image_url || '/static/images/placeholder.jpg'}" alt="${p.name}">
          <div class="flex-grow-1">
            <div class="fw-semibold">${p.name}</div>
            <div class="text-muted small">${qty} × $${p.price.toFixed(2)}</div>
          </div>
          <div class="d-flex flex-column align-items-end">
            <div class="btn-group btn-group-sm" role="group" aria-label="Quantity">
              <button class="btn btn-outline-secondary" data-cart-dec data-product-id="${pid}">−</button>
              <button class="btn btn-outline-secondary disabled">${qty}</button>
              <button class="btn btn-outline-secondary" data-cart-inc data-product-id="${pid}">+</button>
            </div>
            <div class="mt-1 d-flex align-items-center gap-2">
              <span class="fw-semibold">$${subtotal.toFixed(2)}</span>
              <button class="btn btn-link text-danger p-0 small" data-cart-remove data-product-id="${pid}">Remove</button>
            </div>
          </div>
        `;
        cartItemsEl.appendChild(item);
      }catch(e){ /* ignore per item */ }
    }
    cartTotalEl.textContent = `$${total.toFixed(2)}`;
    updateCartCount(entries.length);

    // bind qty controls
    cartItemsEl.querySelectorAll('[data-cart-inc]').forEach(btn => btn.addEventListener('click', ()=> adjustQty(btn.getAttribute('data-product-id'), +1)));
    cartItemsEl.querySelectorAll('[data-cart-dec]').forEach(btn => btn.addEventListener('click', ()=> adjustQty(btn.getAttribute('data-product-id'), -1)));
    cartItemsEl.querySelectorAll('[data-cart-remove]').forEach(btn => btn.addEventListener('click', ()=> removeItem(btn.getAttribute('data-product-id'))));
  }

  async function addToCart(pid){
    await api('/api/cart', {
      method: 'POST',
      body: JSON.stringify({ product_id: pid, quantity: 1 })
    });
    showToast('Added to cart', 'success');
    await renderCartDrawer();
    // Open drawer if available
    const drawer = document.getElementById('cartDrawer');
    if(drawer){
      const offcanvas = bootstrap.Offcanvas.getOrCreateInstance(drawer);
      offcanvas.show();
    }
  }

  function bindAddToCart(){
    document.querySelectorAll('[data-add-to-cart][data-product-id]')
      .forEach(btn => {
        btn.addEventListener('click', async (e)=>{
          e.preventDefault();
          const pid = btn.getAttribute('data-product-id');
          if(!pid) return;
          btn.disabled = true;
          try{ await addToCart(pid); }
          finally{ btn.disabled = false; }
        });
      });
  }

  // Refresh drawer when it opens
  const drawer = document.getElementById('cartDrawer');
  if(drawer){
    drawer.addEventListener('show.bs.offcanvas', renderCartDrawer);
  }

  // Initial bind
  bindAddToCart();
})();
