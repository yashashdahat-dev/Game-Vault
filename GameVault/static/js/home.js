/**
 * Home Page JavaScript - Hero Carousel + Animations
 */
'use strict';

// ── Hero Carousel ─────────────────────────────────────────────────────────
let currentSlide = 0;
let autoSlideTimer = null;
const slides = document.querySelectorAll('.gv-hero-slide');
const dots = document.querySelectorAll('.gv-hero-dot');
const SLIDE_INTERVAL = 5000;

function goToSlide(index) {
    if (!slides.length) return;
    slides[currentSlide].classList.remove('active');
    dots[currentSlide]?.classList.remove('active');
    currentSlide = (index + slides.length) % slides.length;
    slides[currentSlide].classList.add('active');
    dots[currentSlide]?.classList.add('active');
}

function nextSlide() { goToSlide(currentSlide + 1); }
function prevSlide() { goToSlide(currentSlide - 1); }

function startAutoSlide() {
    stopAutoSlide();
    if (slides.length > 1) {
        autoSlideTimer = setInterval(nextSlide, SLIDE_INTERVAL);
    }
}
function stopAutoSlide() { clearInterval(autoSlideTimer); }

// Arrow clicks
const heroPrev = document.getElementById('heroPrev');
const heroNext = document.getElementById('heroNext');
if (heroPrev) heroPrev.addEventListener('click', () => { prevSlide(); startAutoSlide(); });
if (heroNext) heroNext.addEventListener('click', () => { nextSlide(); startAutoSlide(); });

// Pause on hover
const heroSection = document.getElementById('heroSection');
if (heroSection) {
    heroSection.addEventListener('mouseenter', stopAutoSlide);
    heroSection.addEventListener('mouseleave', startAutoSlide);
}

// Touch swipe support
let touchStartX = 0;
if (heroSection) {
    heroSection.addEventListener('touchstart', e => { touchStartX = e.changedTouches[0].screenX; }, { passive: true });
    heroSection.addEventListener('touchend', e => {
        const diff = touchStartX - e.changedTouches[0].screenX;
        if (Math.abs(diff) > 50) { diff > 0 ? nextSlide() : prevSlide(); startAutoSlide(); }
    }, { passive: true });
}

// Keyboard nav
document.addEventListener('keydown', e => {
    if (e.key === 'ArrowLeft') { prevSlide(); startAutoSlide(); }
    if (e.key === 'ArrowRight') { nextSlide(); startAutoSlide(); }
});

// Start auto slide
startAutoSlide();

// ── Scroll Animation Observer ─────────────────────────────────────────────
const animObserver = new IntersectionObserver((entries) => {
    entries.forEach((entry, i) => {
        if (entry.isIntersecting) {
            setTimeout(() => entry.target.classList.add('visible'), i * 60);
            animObserver.unobserve(entry.target);
        }
    });
}, { threshold: 0.08 });

document.querySelectorAll('.animate-in').forEach(el => animObserver.observe(el));
