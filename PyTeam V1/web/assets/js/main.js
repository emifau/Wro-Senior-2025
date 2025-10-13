(function () {
    const navToggle = document.querySelector('.nav-toggle');
    const nav = document.querySelector('#main-nav');
    const links = document.querySelectorAll('#main-nav a');
    const yearEl = document.querySelector('#current-year');

    if (yearEl) {
        yearEl.textContent = new Date().getFullYear();
    }

    if (navToggle && nav) {
        navToggle.addEventListener('click', () => {
            const isOpen = nav.classList.toggle('is-open');
            navToggle.setAttribute('aria-expanded', String(isOpen));
        });

        links.forEach(link => {
            link.addEventListener('click', () => {
                nav.classList.remove('is-open');
                navToggle.setAttribute('aria-expanded', 'false');
            });
        });
    }
})();
