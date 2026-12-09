(function () {
    'use strict';

    var steps = Array.prototype.slice.call(document.querySelectorAll('.tl-step'));

    // ---- Steps light up (and their drawings play) as they scroll in ----
    if ('IntersectionObserver' in window) {
        var io = new IntersectionObserver(function (entries) {
            entries.forEach(function (entry) {
                if (!entry.isIntersecting) return;
                entry.target.classList.add('is-visible');
                io.unobserve(entry.target);
            });
        }, { rootMargin: '0px 0px -18% 0px', threshold: 0.15 });
        steps.forEach(function (step) { io.observe(step); });
    } else {
        steps.forEach(function (step) { step.classList.add('is-visible'); });
    }

    // ---- Rail fills down to the step in the middle of the screen ----
    var wrap = document.querySelector('.tl-wrap');
    var rail = document.querySelector('.tl-rail');
    function fillRail() {
        if (!wrap || !rail) return;
        var box = rail.getBoundingClientRect();
        var p = (window.innerHeight * 0.55 - box.top) / box.height;
        rail.style.setProperty('--p', Math.max(0, Math.min(1, p)).toFixed(4));
    }
    var ticking = false;
    window.addEventListener('scroll', function () {
        if (ticking) return;
        ticking = true;
        requestAnimationFrame(function () { fillRail(); ticking = false; });
    }, { passive: true });
    window.addEventListener('resize', fillRail);
    fillRail();

    // ---- Videos play in a pop-up; the link itself opens in a new tab as a fallback ----
    var modal = document.getElementById('vid-modal');
    var frame = document.getElementById('vid-modal-frame');
    var title = document.getElementById('vid-modal-title');
    var openLink = document.getElementById('vid-modal-open');
    var canPopUp = modal && typeof modal.showModal === 'function';

    document.querySelectorAll('.vid-btn[data-embed]').forEach(function (btn) {
        btn.addEventListener('click', function (e) {
            if (!canPopUp || e.ctrlKey || e.metaKey || e.shiftKey) return; // let the link open normally
            e.preventDefault();
            title.textContent = btn.getAttribute('data-title') || 'Video';
            openLink.href = btn.href;
            modal.classList.toggle('is-tall', btn.getAttribute('data-shape') === 'tall');
            frame.src = btn.getAttribute('data-embed');
            modal.showModal();
        });
    });

    if (canPopUp) {
        var close = function () { modal.close(); };
        modal.querySelector('.vid-modal-close').addEventListener('click', close);
        // A click on the dimmed backdrop (outside the dialog box) closes it.
        modal.addEventListener('click', function (e) {
            var r = modal.getBoundingClientRect();
            if (e.clientX < r.left || e.clientX > r.right || e.clientY < r.top || e.clientY > r.bottom) close();
        });
        // Stop the video when the pop-up closes (button, backdrop or Esc).
        modal.addEventListener('close', function () { frame.src = 'about:blank'; });
    }

    // ---- "Copy link to this step" ----
    document.querySelectorAll('.tl-copy').forEach(function (btn) {
        var label = btn.querySelector('span');
        var original = label.textContent;
        btn.addEventListener('click', function () {
            var url = location.href.split('#')[0] + '#' + btn.getAttribute('data-anchor');
            var done = function () {
                btn.classList.add('is-copied');
                label.textContent = 'Link copied';
                setTimeout(function () { btn.classList.remove('is-copied'); label.textContent = original; }, 2200);
            };
            if (navigator.clipboard && window.isSecureContext) {
                navigator.clipboard.writeText(url).then(done, function () { window.prompt('Copy this link:', url); });
            } else {
                window.prompt('Copy this link:', url);
            }
        });
    });
})();
