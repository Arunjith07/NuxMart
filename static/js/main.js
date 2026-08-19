/* static/js/main.js */

document.addEventListener('DOMContentLoaded', function () {

  // ─── Auto-dismiss alerts after 5 seconds ───
  document.querySelectorAll('.alert.alert-dismissible').forEach(function (alert) {
    setTimeout(function () {
      const bsAlert = bootstrap.Alert.getOrCreateInstance(alert);
      if (bsAlert) bsAlert.close();
    }, 5000);
  });

  // ─── Back to top button ───
  const btn = document.createElement('button');
  btn.id = 'backToTop';
  btn.innerHTML = '<i class="bi bi-arrow-up"></i>';
  btn.title = 'Back to top';
  document.body.appendChild(btn);

  window.addEventListener('scroll', function () {
    btn.style.display = window.scrollY > 300 ? 'flex' : 'none';
  });
  btn.addEventListener('click', function () {
    window.scrollTo({ top: 0, behavior: 'smooth' });
  });

  // ─── Quantity input validation ───
  document.querySelectorAll('input[type="number"][name="quantity"]').forEach(function (input) {
    input.addEventListener('change', function () {
      const min = parseInt(this.min) || 1;
      const max = parseInt(this.max) || 9999;
      let val = parseInt(this.value);
      if (isNaN(val) || val < min) this.value = min;
      if (val > max) this.value = max;
    });
  });

  // ─── Confirm before delete forms ───
  document.querySelectorAll('[data-confirm]').forEach(function (el) {
    el.addEventListener('click', function (e) {
      if (!confirm(this.getAttribute('data-confirm'))) {
        e.preventDefault();
      }
    });
  });

  // ─── Image preview for file inputs ───
  document.querySelectorAll('input[type="file"][data-preview]').forEach(function (input) {
    input.addEventListener('change', function () {
      const previewId = this.getAttribute('data-preview');
      const preview = document.getElementById(previewId);
      if (preview && this.files[0]) {
        const reader = new FileReader();
        reader.onload = function (e) {
          preview.src = e.target.result;
          preview.style.display = 'block';
        };
        reader.readAsDataURL(this.files[0]);
      }
    });
  });

  // ─── Sticky navbar shadow on scroll ───
  const navbar = document.querySelector('.navbar');
  if (navbar) {
    window.addEventListener('scroll', function () {
      if (window.scrollY > 10) {
        navbar.style.boxShadow = '0 4px 12px rgba(0,0,0,0.1)';
      } else {
        navbar.style.boxShadow = '0 1px 3px rgba(0,0,0,0.1)';
      }
    });
  }

  // ─── Price discount calculator (product upload form) ───
  const priceInput = document.querySelector('input[name="price"]');
  const mrpInput = document.querySelector('input[name="mrp"]');
  if (priceInput && mrpInput) {
    function updateDiscount() {
      const price = parseFloat(priceInput.value);
      const mrp = parseFloat(mrpInput.value);
      let hint = document.getElementById('discountHint');
      if (!hint) {
        hint = document.createElement('div');
        hint.id = 'discountHint';
        hint.className = 'form-text text-success fw-600 mt-1';
        priceInput.parentNode.appendChild(hint);
      }
      if (price && mrp && mrp > price) {
        const pct = Math.round(((mrp - price) / mrp) * 100);
        hint.textContent = `✓ ${pct}% discount from MRP`;
      } else if (price && mrp && price > mrp) {
        hint.className = 'form-text text-danger fw-600 mt-1';
        hint.textContent = '✗ Selling price cannot exceed MRP';
      } else {
        hint.textContent = '';
      }
    }
    priceInput.addEventListener('input', updateDiscount);
    mrpInput.addEventListener('input', updateDiscount);
  }

});
