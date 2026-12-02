/* SwiftCourier – client-side behaviour (plain JavaScript + Fetch API) */
document.addEventListener("DOMContentLoaded", () => {
  const csrfInput = document.querySelector("[name=csrfmiddlewaretoken]");
  const csrfToken = csrfInput ? csrfInput.value : "";

  /* ---- mobile menu ---- */
  const toggle = document.getElementById("navToggle");
  const links = document.getElementById("navLinks");
  if (toggle && links) toggle.addEventListener("click", () => links.classList.toggle("open"));

  /* ---- toast helper ---- */
  const toast = document.getElementById("toast");
  let toastTimer;
  function showToast(text, isError = false) {
    if (!toast) return;
    toast.textContent = text;
    toast.className = "toast show" + (isError ? " error" : "");
    clearTimeout(toastTimer);
    toastTimer = setTimeout(() => (toast.className = "toast"), 3200);
  }

  /* ---- dismiss / auto-hide flash messages ---- */
  document.querySelectorAll(".alert-close").forEach((btn) =>
    btn.addEventListener("click", () => btn.parentElement.remove()));
  setTimeout(() => document.querySelectorAll(".messages .alert-success").forEach((a) => a.remove()), 6000);

  /* ---- AJAX 1 (admin): change booking status without reloading ---- */
  document.querySelectorAll(".status-select").forEach((select) => {
    select.addEventListener("change", async () => {
      const previous = select.dataset.current;
      const badge = document.getElementById(select.dataset.badge);
      const body = new FormData();
      body.append("status", select.value);
      select.disabled = true;
      try {
        const response = await fetch(select.dataset.url, {
          method: "POST",
          headers: { "X-CSRFToken": csrfToken, "X-Requested-With": "XMLHttpRequest" },
          body,
        });
        const data = await response.json();
        if (!response.ok || !data.ok) throw new Error(data.error || "Update failed");
        select.dataset.current = data.status;
        if (badge) {
          badge.textContent = data.label;
          badge.className = "badge st-" + data.status.toLowerCase();
        }
        showToast(data.message);
      } catch (err) {
        select.value = previous;
        showToast(err.message, true);
      } finally {
        select.disabled = false;
      }
    });
  });

  /* ---- AJAX 2 (customer/admin): live fare estimate on the booking form ---- */
  const form = document.getElementById("bookingForm");
  if (form) {
    const amountEl = document.getElementById("fareAmount");
    const metaEl = document.getElementById("fareMeta");
    let timer;
    async function updateFare() {
      const service = form.elements["service"].value;
      const weight = form.elements["weight_kg"].value;
      if (!service || !weight) {
        amountEl.textContent = "₹ —";
        metaEl.textContent = "Select a service and enter the weight.";
        return;
      }
      const params = new URLSearchParams({ service, weight });
      form.querySelectorAll("input[name=addons]:checked").forEach((c) => params.append("addons", c.value));
      try {
        const response = await fetch(form.dataset.fareUrl + "?" + params.toString(), {
          headers: { "X-Requested-With": "XMLHttpRequest" },
        });
        const data = await response.json();
        if (!response.ok || !data.ok) throw new Error(data.error);
        amountEl.textContent = "₹ " + Number(data.amount).toFixed(2);
        metaEl.textContent = "Delivery in about " + data.est_days + " day(s).";
      } catch (err) {
        amountEl.textContent = "₹ —";
        metaEl.textContent = err.message || "Could not calculate fare.";
      }
    }
    const schedule = () => { clearTimeout(timer); timer = setTimeout(updateFare, 250); };
    form.addEventListener("input", schedule);
    form.addEventListener("change", schedule);
    schedule();
  }

  /* ---- small client-side helpers: digits-only phone fields ---- */
  document.querySelectorAll("input[name=phone], input[name=receiver_phone]").forEach((input) => {
    input.setAttribute("inputmode", "numeric");
    input.setAttribute("maxlength", "10");
    input.addEventListener("input", () => (input.value = input.value.replace(/\D/g, "")));
  });
});
