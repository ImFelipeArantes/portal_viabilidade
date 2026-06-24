// Portal Viabilidade - Main JavaScript
document.addEventListener('DOMContentLoaded', function() {
    var hamburger = document.getElementById('hamburgerBtn');
    var sidebar = document.getElementById('sidebar');
    var overlay = document.getElementById('sidebarOverlay');

    if (hamburger) {
        hamburger.addEventListener('click', function() {
            sidebar.classList.toggle('active');
            overlay.classList.toggle('active');
        });
    }
    if (overlay) {
        overlay.addEventListener('click', function() {
            sidebar.classList.remove('active');
            overlay.classList.remove('active');
        });
    }

    // Auto-dismiss alerts after 5 seconds
    var alerts = document.querySelectorAll('[data-auto-dismiss]');
    alerts.forEach(function(alert) {
        setTimeout(function() {
            alert.style.animation = 'fadeOut 0.3s ease forwards';
            setTimeout(function() { alert.remove(); }, 300);
        }, 5000);
    });

    // Permissions: Select All per ROW
    var rowSelectors = document.querySelectorAll('.row-select-all');
    rowSelectors.forEach(function(checkbox) {
        checkbox.addEventListener('change', function() {
            var tr = this.closest('tr');
            var boxes = tr.querySelectorAll('input[type=checkbox]:not(.row-select-all)');
            var checked = this.checked;
            boxes.forEach(function(b) { b.checked = checked; });
        });
    });

    // Permissions: Select All per COLUMN
    var colSelectors = document.querySelectorAll('.col-select-all');
    colSelectors.forEach(function(checkbox) {
        checkbox.addEventListener('change', function() {
            var col = this.getAttribute('data-col');
            var table = document.getElementById('permissionsTable');
            if (!table) return;
            var boxes = table.querySelectorAll('input[data-action="' + col + '"]');
            var checked = this.checked;
            boxes.forEach(function(b) { b.checked = checked; });
        });
    });

    // Confirm before toggling active status
    var toggleLinks = document.querySelectorAll('.toggle-active-link');
    toggleLinks.forEach(function(link) {
        link.addEventListener('click', function(e) {
            var action = this.textContent.trim();
            if (!confirm('Tem certeza que deseja ' + action.toLowerCase() + ' este usuario?')) {
                e.preventDefault();
            }
        });
    });
});
