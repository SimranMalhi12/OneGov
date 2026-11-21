// OneGov - Unified Government Services Integration Platform JS

document.addEventListener('DOMContentLoaded', function () {
    // Initialize Bootstrap tooltips
    const tooltipTriggerList = [].slice.call(document.querySelectorAll('[data-bs-toggle="tooltip"]'));
    tooltipTriggerList.map(function (tooltipTriggerEl) {
        return new bootstrap.Tooltip(tooltipTriggerEl);
    });

    // Auto-dismiss alerts after 6 seconds
    const alerts = document.querySelectorAll('.alert-dismissible');
    alerts.forEach(function (alert) {
        setTimeout(function () {
            try {
                const bsAlert = new bootstrap.Alert(alert);
                bsAlert.close();
            } catch (e) {}
        }, 6000);
    });

    // Copy to clipboard helper
    const copyBtns = document.querySelectorAll('.copy-trigger');
    copyBtns.forEach(function (btn) {
        btn.addEventListener('click', function () {
            const text = this.getAttribute('data-copy-text');
            if (text) {
                navigator.clipboard.writeText(text).then(function () {
                    const originalHtml = btn.innerHTML;
                    btn.innerHTML = '<i class="fa-solid fa-check text-success"></i> Copied!';
                    setTimeout(function () {
                        btn.innerHTML = originalHtml;
                    }, 2000);
                });
            }
        });
    });

    // Quick demo login credential filler
    const demoLoginBtns = document.querySelectorAll('.fill-demo-login');
    demoLoginBtns.forEach(function (btn) {
        btn.addEventListener('click', function () {
            const user = this.getAttribute('data-user');
            const pass = this.getAttribute('data-pass');
            const userInput = document.getElementById('id_username') || document.querySelector('input[name="username"]');
            const passInput = document.getElementById('id_password') || document.querySelector('input[name="password"]');
            if (userInput && passInput) {
                userInput.value = user;
                passInput.value = pass;
            }
        });
    });
});
