document.addEventListener('DOMContentLoaded', function () {
    document.querySelectorAll('.bar-fill').forEach(function(el) {
        let value = parseFloat(el.getAttribute('data-width'));

        if (value <= 1) {
            value = value * 100;
        }

        el.style.width = value + '%';
    });
});
// VisionCaption AI - Main JavaScript

document.addEventListener('DOMContentLoaded', function() {
    // Initialize components
    initNavbar();
    initTooltips();
    initAnimations();
    initPWA();
    initNetworkStatus();
});

/**
 * Register Service Worker and wire Install App prompts (Android/Desktop + iOS guide)
 */
function initPWA() {
    if ('serviceWorker' in navigator) {
        navigator.serviceWorker.register('/sw.js', { scope: '/' }).catch(function(err) {
            console.warn('Service worker registration skipped:', err);
        });
    }

    const desktopItem = document.getElementById('desktop-install-item');
    const desktopBtn = document.getElementById('desktop-install-btn');
    const mobileBtn = document.getElementById('mobile-install-btn');
    let deferredPrompt = null;

    const showInstallButtons = function() {
        if (desktopItem) desktopItem.classList.remove('d-none');
        if (mobileBtn) mobileBtn.classList.remove('d-none');
    };

    const hideInstallButtons = function() {
        if (desktopItem) desktopItem.classList.add('d-none');
        if (mobileBtn) mobileBtn.classList.add('d-none');
    };

    const isStandalone = window.matchMedia('(display-mode: standalone)').matches || window.navigator.standalone === true;
    if (isStandalone) return;

    window.addEventListener('beforeinstallprompt', function(e) {
        e.preventDefault();
        deferredPrompt = e;
        showInstallButtons();
    });

    window.addEventListener('appinstalled', function() {
        deferredPrompt = null;
        hideInstallButtons();
    });

    const handleInstallClick = async function() {
        if (deferredPrompt) {
            deferredPrompt.prompt();
            try {
                await deferredPrompt.userChoice;
            } catch (err) {
                console.warn('Install prompt error:', err);
            }
            deferredPrompt = null;
            hideInstallButtons();
            return;
        }
        const iosModalEl = document.getElementById('iosInstallModal');
        if (iosModalEl && window.bootstrap) {
            new bootstrap.Modal(iosModalEl).show();
        }
    };

    if (desktopBtn) desktopBtn.addEventListener('click', handleInstallClick);
    if (mobileBtn) mobileBtn.addEventListener('click', handleInstallClick);

    // Show Install button on iOS Safari where beforeinstallprompt isn't emitted
    const isIOS = /iphone|ipad|ipod/i.test(window.navigator.userAgent);
    if (isIOS && mobileBtn) {
        mobileBtn.classList.remove('d-none');
    }
}

/**
 * Show live offline/online banner
 */
function initNetworkStatus() {
    const banner = document.getElementById('network-status-banner');
    if (!banner) return;

    const update = function() {
        if (navigator.onLine) {
            banner.classList.add('d-none');
        } else {
            banner.classList.remove('d-none');
        }
    };

    window.addEventListener('online', update);
    window.addEventListener('offline', update);
    update();
}

/**
 * Navbar scroll effect
 */
function initNavbar() {
    const navbar = document.querySelector('.navbar');
    if (!navbar) return;
    
    window.addEventListener('scroll', function() {
        if (window.scrollY > 50) {
            navbar.classList.add('navbar-scrolled');
        } else {
            navbar.classList.remove('navbar-scrolled');
        }
    });
}

/**
 * Initialize Bootstrap tooltips
 */
function initTooltips() {
    const tooltipTriggerList = [].slice.call(document.querySelectorAll('[data-bs-toggle="tooltip"]'));
    tooltipTriggerList.forEach(function(tooltipTriggerEl) {
        new bootstrap.Tooltip(tooltipTriggerEl);
    });
}

/**
 * Add entrance animations
 */
function initAnimations() {
    // Animate elements with .animate-fade-in class
    const fadeElements = document.querySelectorAll('.animate-fade-in');
    fadeElements.forEach(function(el, index) {
        el.style.animationDelay = (index * 0.1) + 's';
    });
}

/**
 * Show notification message
 */
function showNotification(message, type = 'info') {
    const alertDiv = document.createElement('div');
    alertDiv.className = `alert alert-${type} alert-dismissible fade show`;
    alertDiv.setAttribute('role', 'alert');
    alertDiv.innerHTML = `
        ${message}
        <button type="button" class="btn-close" data-bs-dismiss="alert"></button>
    `;
    
    const container = document.querySelector('.main-content');
    if (container) {
        container.insertBefore(alertDiv, container.firstChild);
        
        // Auto dismiss after 5 seconds
        setTimeout(function() {
            alertDiv.remove();
        }, 5000);
    }
}

/**
 * Format file size
 */
function formatBytes(bytes, decimals = 2) {
    if (bytes === 0) return '0 Bytes';
    
    const k = 1024;
    const dm = decimals < 0 ? 0 : decimals;
    const sizes = ['Bytes', 'KB', 'MB', 'GB'];
    
    const i = Math.floor(Math.log(bytes) / Math.log(k));
    
    return parseFloat((bytes / Math.pow(k, i)).toFixed(dm)) + ' ' + sizes[i];
}

/**
 * Debounce function
 */
function debounce(func, wait) {
    let timeout;
    return function executedFunction(...args) {
        const later = function() {
            clearTimeout(timeout);
            func(...args);
        };
        clearTimeout(timeout);
        timeout = setTimeout(later, wait);
    };
}

/**
 * Get CSRF token
 */
function getCSRFToken() {
    return document.querySelector('[name=csrfmiddlewaretoken]')?.value || '';
}