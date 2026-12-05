// Comfort helpers only: every page and form still works when JavaScript is off.

document.addEventListener("DOMContentLoaded", function () {
  // 1. Toasts: hide automatically after 4 seconds
  var toastContainer = document.querySelector(".rf-toast-live.is-show");
  if (toastContainer) {
    setTimeout(function () {
      toastContainer.classList.remove("is-show");
    }, 4000);
  }

  // 2. Character counter: turns green (rf-hint--ok) at 20 characters
  function updateCounter(textarea) {
    var wrapper = textarea.parentElement;
    if (!wrapper) return;
    var counter = wrapper.querySelector("[data-counter]");
    if (!counter) return;

    var length = textarea.value.trim().length;
    var minLength = parseInt(textarea.getAttribute("data-min") || "20", 10);
    counter.textContent = length + " / " + minLength;

    var hint = counter.closest(".rf-hint");
    if (hint) {
      hint.classList.toggle("rf-hint--ok", length >= minLength);
      hint.classList.toggle("rf-hint--error", length > 0 && length < minLength);
    }
  }

  var countedFields = document.querySelectorAll("[data-count]");
  countedFields.forEach(function (field) {
    updateCounter(field);
    field.addEventListener("input", function () {
      updateCounter(field);
    });
  });

  // 3. Found / Lost switch highlight (and optional hidden type input sync)
  document.addEventListener("click", function (event) {
    var segButton = event.target.closest(".rf-seg button, [data-seg] button");
    if (segButton) {
      var group = segButton.closest(".rf-seg, [data-seg]");
      if (group) {
        group.querySelectorAll("button").forEach(function (btn) {
          btn.setAttribute("aria-pressed", String(btn === segButton));
        });

        var chosenType = segButton.getAttribute("data-type");
        if (chosenType) {
          var form = segButton.closest("form");
          var hiddenTypeInput = form ? form.querySelector('input[name="type"]') : null;
          if (hiddenTypeInput) {
            hiddenTypeInput.value = chosenType;
          }
        }
      }
      return;
    }

    // 4a. Modal open
    var openTrigger = event.target.closest("[data-open-modal]");
    if (openTrigger) {
      var targetId = openTrigger.getAttribute("data-open-modal");
      var modalBackdrop = targetId ? document.getElementById(targetId) : null;
      if (modalBackdrop) {
        modalBackdrop.hidden = false;
      }
      return;
    }

    // 4b. Modal close (via close button or clicking the dark scrim outside .rf-modal)
    var closeTrigger = event.target.closest('[data-close-modal], .rf-modal [aria-label="Close"]');
    if (closeTrigger) {
      var scrim = closeTrigger.closest(".rf-scrim");
      if (scrim) {
        scrim.hidden = true;
      }
      return;
    }

    if (event.target.classList && event.target.classList.contains("rf-scrim")) {
      event.target.hidden = true;
    }
  });

  // Close open modal on Escape key
  document.addEventListener("keydown", function (event) {
    if (event.key === "Escape") {
      document.querySelectorAll(".rf-scrim:not([hidden])").forEach(function (scrim) {
        scrim.hidden = true;
      });
    }
  });
});