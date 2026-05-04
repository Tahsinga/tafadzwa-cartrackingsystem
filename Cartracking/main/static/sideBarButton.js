// Hamburger menu and sidebar toggle
document.addEventListener('DOMContentLoaded', function () {
  const hamburgerBtn = document.getElementById('hamburger-btn');
  const sidebar = document.querySelector('.sidebar');

  // Toggle sidebar when hamburger is clicked
  if (hamburgerBtn) {
    hamburgerBtn.addEventListener('click', function (e) {
      e.stopPropagation();
      sidebar.classList.toggle('open');
      sidebar.classList.toggle('closed');
    });
  }

  // Close sidebar when clicking outside on mobile/tablets
  document.addEventListener('click', function (e) {
    if (sidebar && window.innerWidth <= 768) {
      if (!sidebar.contains(e.target) && !hamburgerBtn.contains(e.target)) {
        sidebar.classList.remove('open');
        sidebar.classList.add('closed');
      }
    }
  });

  // Close sidebar on Escape key
  document.addEventListener('keydown', function (e) {
    if (e.key === 'Escape' && sidebar) {
      sidebar.classList.remove('open');
      sidebar.classList.add('closed');
    }
  });

  // Sidebar vehicle popup wiring
  // Generic sidebar popup wiring
  // Any sidebar trigger (e.g. <a class="nav-item" data-popup-target="#myPopup">) will open the element
  // referenced by the selector in `data-popup-target`.

  // Find all triggers with data-popup-target
  const triggers = Array.from(document.querySelectorAll('[data-popup-target]'));

  // Keep track of currently open popup so clicks/outside can close it
  let openPopup = null;

  function show(popupEl, triggerEl) {
    if (!popupEl) return;
    popupEl.classList.add('show');
    popupEl.setAttribute('aria-hidden', 'false');
    openPopup = { el: popupEl, trigger: triggerEl };
  }

  function hide(popupEl) {
    if (!popupEl) return;
    popupEl.classList.remove('show');
    popupEl.setAttribute('aria-hidden', 'true');
    if (openPopup && openPopup.el === popupEl) openPopup = null;
  }

  // Wire each trigger
  triggers.forEach(tr => {
    const selector = tr.getAttribute('data-popup-target');
    if (!selector) return;
    const popup = document.querySelector(selector);
    if (!popup) return;

    // ensure ARIA initial state
    popup.setAttribute('aria-hidden', 'true');

    tr.addEventListener('click', function (e) {
      e.preventDefault();
      e.stopPropagation();
      // toggle behavior
      if (openPopup && openPopup.el === popup) {
        hide(popup);
      } else {
        // if another popup open, close it first
        if (openPopup && openPopup.el) hide(openPopup.el);
        show(popup, tr);
      }
    });

    // find any close buttons inside popup (by class .closeBtn or data-close)
    const closeBtns = popup.querySelectorAll('.closeBtn, [data-close]');
    closeBtns.forEach(cb => cb.addEventListener('click', function (ev) { ev.stopPropagation(); hide(popup); }));
  });

  // Close when clicking outside any open popup
  document.addEventListener('click', function (e) {
    if (!openPopup || !openPopup.el) return;
    const target = e.target;
    if (openPopup.el.contains(target)) return; // click inside popup
    if (openPopup.trigger && openPopup.trigger.contains(target)) return; // clicking the opener
    hide(openPopup.el);
  });

  // Close on Escape
  document.addEventListener('keydown', function (e) {
    if (e.key === 'Escape' && openPopup && openPopup.el) {
      hide(openPopup.el);
    }
  });
});