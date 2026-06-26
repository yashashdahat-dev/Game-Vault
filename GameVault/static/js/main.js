/**
 * GameVault - Main JavaScript
 * Global utilities: search, toast, cart/wishlist AJAX, scroll animations
 */

'use strict';

// ── Toast Notification System ─────────────────────────────────────────────
function showToast(message, type = 'info', title = '', duration = 4000) {
    const icons = {
        success: 'fa-circle-check',
        error: 'fa-circle-xmark',
        warning: 'fa-triangle-exclamation',
        info: 'fa-circle-info'
    };
    const container = document.getElementById('toastContainer');
    if (!container) return;

    const toast = document.createElement('div');
    toast.className = `gv-toast ${type}`;
    toast.innerHTML = `
        <i class="fas ${icons[type] || icons.info} gv-toast-icon"></i>
        <div class="gv-toast-body">
            ${title ? `<div class="gv-toast-title">${title}</div>` : ''}
            <div>${message}</div>
        </div>
        <button onclick="this.parentElement.remove()" style="background:none;border:none;color:var(--text-muted);cursor:pointer;padding:0 0 0 8px;font-size:0.8rem;"><i class="fas fa-times"></i></button>
    `;
    container.appendChild(toast);
    setTimeout(() => {
        toast.style.animation = 'fadeOut 0.4s forwards';
        setTimeout(() => toast.remove(), 400);
    }, duration);
}

// ── Cart Operations ──────────────────────────────────────────────────────
async function addToCart(gameId, gameTitle) {
    try {
        const res = await fetch('/cart/add', {
            method: 'POST',
            headers: { 'Content-Type': 'application/json' },
            body: JSON.stringify({ game_id: gameId })
        });
        const data = await res.json();
        if (data.success) {
            showToast(`${gameTitle} added to cart! 🛒`, 'success');
            updateCartBadge(data.cart_count);
        } else {
            showToast(data.message, data.in_cart ? 'warning' : 'error');
        }
    } catch (e) {
        showToast('Please sign in to add to cart.', 'warning');
    }
}

async function removeFromCart(gameId, elementToRemove) {
    try {
        const res = await fetch('/cart/remove', {
            method: 'POST',
            headers: { 'Content-Type': 'application/json' },
            body: JSON.stringify({ game_id: gameId })
        });
        const data = await res.json();
        if (data.success) {
            showToast('Item removed from cart.', 'info');
            updateCartBadge(data.cart_count);
            if (elementToRemove) {
                elementToRemove.style.animation = 'fadeOut 0.3s forwards';
                setTimeout(() => { elementToRemove.remove(); recalcCart(); }, 300);
            }
        }
    } catch (e) { showToast('Error removing item.', 'error'); }
}

function updateCartBadge(count) {
    const badge = document.getElementById('cartBadge');
    if (badge) {
        badge.textContent = count;
        badge.style.display = count > 0 ? 'flex' : 'none';
    }
}

// ── Wishlist Operations ───────────────────────────────────────────────────
async function toggleWishlist(gameId, gameTitle, btn) {
    try {
        const res = await fetch('/wishlist/add', {
            method: 'POST',
            headers: { 'Content-Type': 'application/json' },
            body: JSON.stringify({ game_id: gameId })
        });
        const data = await res.json();
        if (data.success) {
            showToast(data.message, 'success');
            // Update wishlist badge
            const wishBadge = document.querySelector('.gv-icon-btn .gv-badge');
            if (data.wishlist_count !== undefined) {
                const iconBtn = document.querySelector('a[href*="wishlist"] .gv-badge');
                if (iconBtn) {
                    iconBtn.textContent = data.wishlist_count;
                    iconBtn.style.display = data.wishlist_count > 0 ? 'flex' : 'none';
                }
            }
            // Toggle button icon if passed
            if (btn) {
                const icon = btn.querySelector('i');
                if (icon) {
                    icon.className = data.in_wishlist ? 'fas fa-heart' : 'far fa-heart';
                    if (data.in_wishlist) { icon.style.color = '#f44336'; }
                    else { icon.style.color = ''; }
                }
            }
        } else {
            showToast(data.message || 'Please sign in first.', 'warning');
        }
    } catch (e) { showToast('Please sign in to use wishlist.', 'warning'); }
}

// ── Live Search ───────────────────────────────────────────────────────────
let searchTimeout = null;
const navSearch = document.getElementById('navSearch');
const searchResults = document.getElementById('searchResults');

if (navSearch && searchResults) {
    navSearch.addEventListener('input', function() {
        clearTimeout(searchTimeout);
        const q = this.value.trim();
        if (q.length < 2) { searchResults.classList.remove('show'); return; }

        searchTimeout = setTimeout(async () => {
            try {
                const res = await fetch(`/api/search?q=${encodeURIComponent(q)}`);
                const games = await res.json();
                renderSearchResults(games, q);
            } catch (e) {}
        }, 280);
    });

    navSearch.addEventListener('keydown', function(e) {
        if (e.key === 'Enter') {
            searchResults.classList.remove('show');
            window.location.href = `/games/?q=${encodeURIComponent(this.value)}`;
        }
    });

    document.addEventListener('click', function(e) {
        if (!e.target.closest('.gv-search-box')) {
            searchResults.classList.remove('show');
        }
    });
}

function renderSearchResults(games, query) {
    if (!games.length) {
        searchResults.innerHTML = `<div style="padding:16px;text-align:center;color:var(--text-muted);font-size:0.85rem;"><i class="fas fa-search me-2"></i>No results for "${query}"</div>`;
        searchResults.classList.add('show');
        return;
    }
    searchResults.innerHTML = games.map(g => `
        <div class="gv-search-result-item" onclick="window.location='/games/${g.slug}'">
            <img class="gv-search-result-img"
                 src="/static/images/games/${g.image}"
                 alt="${g.title}"
                 onerror="this.src='https://via.placeholder.com/48x32/1a1a24/0078f0?text=GV'">
            <div class="gv-search-result-info">
                <div class="gv-search-result-title">${g.title}</div>
                <div class="gv-search-result-genre">${g.genre}</div>
            </div>
            <div class="gv-search-result-price">$${g.price.toFixed(2)}</div>
        </div>
    `).join('') + `
        <div style="padding:10px 14px;border-top:1px solid var(--border);text-align:center;">
            <a href="/games/?q=${encodeURIComponent(query)}" style="font-size:0.8rem;color:var(--accent-bright);font-weight:600;">
                View all results <i class="fas fa-arrow-right ms-1"></i>
            </a>
        </div>
    `;
    searchResults.classList.add('show');
}

// ── Scroll Animations ─────────────────────────────────────────────────────
const observer = new IntersectionObserver((entries) => {
    entries.forEach(entry => {
        if (entry.isIntersecting) {
            entry.target.classList.add('visible');
            observer.unobserve(entry.target);
        }
    });
}, { threshold: 0.1, rootMargin: '0px 0px -40px 0px' });

document.querySelectorAll('.animate-in').forEach(el => observer.observe(el));

// ── Navbar Scroll Effect ──────────────────────────────────────────────────
const navbar = document.getElementById('mainNav');
if (navbar) {
    window.addEventListener('scroll', () => {
        navbar.classList.toggle('scrolled', window.scrollY > 20);
    }, { passive: true });
}

// ── Coupon Application ────────────────────────────────────────────────────
async function applyCoupon(couponCode, subtotal) {
    try {
        const res = await fetch('/cart/apply-coupon', {
            method: 'POST',
            headers: { 'Content-Type': 'application/json' },
            body: JSON.stringify({ code: couponCode })
        });
        const data = await res.json();
        if (data.success) {
            showToast(data.message, 'success', '🎟️ Coupon Applied!');
            return data.discount_percent;
        } else {
            showToast(data.message, 'error');
            return 0;
        }
    } catch (e) { showToast('Failed to apply coupon.', 'error'); return 0; }
}

// ── Recalculate Cart ──────────────────────────────────────────────────────
function recalcCart() {
    const rows = document.querySelectorAll('[data-cart-price]');
    let subtotal = 0;
    rows.forEach(r => { subtotal += parseFloat(r.dataset.cartPrice || 0); });
    const taxEl = document.getElementById('cartTax');
    const totalEl = document.getElementById('cartTotal');
    const subEl = document.getElementById('cartSubtotal');
    if (subEl) subEl.textContent = `$${subtotal.toFixed(2)}`;
    const tax = subtotal * 0.18;
    if (taxEl) taxEl.textContent = `$${tax.toFixed(2)}`;
    if (totalEl) totalEl.textContent = `$${(subtotal + tax).toFixed(2)}`;
    if (rows.length === 0) {
        const empty = document.getElementById('cartEmpty');
        const table = document.getElementById('cartTable');
        if (empty) empty.style.display = 'block';
        if (table) table.style.display = 'none';
    }
}

// ── Image Error Fallback ─────────────────────────────────────────────────
document.addEventListener('error', function(e) {
    if (e.target.tagName === 'IMG') {
        e.target.src = 'https://via.placeholder.com/400x240/111118/0078f0?text=GameVault';
    }
}, true);

// ── Utility: Format Price ─────────────────────────────────────────────────
function formatPrice(price) {
    return `$${parseFloat(price).toFixed(2)}`;
}
