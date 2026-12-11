/* Pattoune — comportements des composants (optionnel, amélioration progressive, sans dépendance).
   <script src="/pattoune/js/pattoune.js" defer></script>
   - .pt-chips[data-pt-single] > .pt-chip[aria-pressed] : une seule pastille active ; sinon bascule libre.
     Émet « pt:filter » sur le groupe (detail : { value, pressed }), valeur = data-value ou texte.
   - .pt-product__fav : bascule aria-pressed et le libellé « Ajouter aux / Retirer des favoris ».
   - [data-pt-open="ID"] ouvre <dialog id="ID"> ; [data-pt-close] ferme le dialogue parent.
   - .pt-qty [data-pt-step="-1|1"] : incrémente l'<input> voisin dans ses bornes min/max.
   Les frameworks (React, Vue…) gèrent ces états eux-mêmes : ne pas charger ce script dans ce cas. */
(function () {
  "use strict";
  document.addEventListener("click", function (e) {
    var t = e.target.closest ? e.target : e.target.parentElement;
    if (!t) return;

    var chip = t.closest(".pt-chip[aria-pressed]");
    if (chip) {
      var group = chip.closest(".pt-chips");
      var pressed = chip.getAttribute("aria-pressed") !== "true";
      if (group && group.hasAttribute("data-pt-single")) {
        group.querySelectorAll(".pt-chip[aria-pressed]").forEach(function (c) { c.setAttribute("aria-pressed", "false"); });
        pressed = true;
      }
      chip.setAttribute("aria-pressed", String(pressed));
      (group || chip).dispatchEvent(new CustomEvent("pt:filter", { bubbles: true,
        detail: { value: chip.dataset.value || chip.textContent.trim(), pressed: pressed } }));
      return;
    }

    var fav = t.closest(".pt-product__fav");
    if (fav) {
      var on = fav.getAttribute("aria-pressed") !== "true";
      fav.setAttribute("aria-pressed", String(on));
      var label = fav.getAttribute("aria-label") || "";
      fav.setAttribute("aria-label", on ? label.replace(/^Ajouter aux/, "Retirer des") : label.replace(/^Retirer des/, "Ajouter aux"));
      return;
    }

    var opener = t.closest("[data-pt-open]");
    if (opener) {
      var dlg = document.getElementById(opener.getAttribute("data-pt-open"));
      if (dlg && dlg.showModal) dlg.showModal();
      return;
    }
    var closer = t.closest("[data-pt-close]");
    if (closer) {
      var d = closer.closest("dialog");
      if (d) d.close();
      return;
    }

    var step = t.closest(".pt-qty [data-pt-step]");
    if (step) {
      var input = step.closest(".pt-qty").querySelector("input");
      if (!input) return;
      var v = (parseInt(input.value, 10) || 0) + parseInt(step.getAttribute("data-pt-step"), 10);
      var min = input.min !== "" ? parseInt(input.min, 10) : 0;
      var max = input.max !== "" ? parseInt(input.max, 10) : Infinity;
      input.value = String(Math.min(max, Math.max(min, v)));
      input.dispatchEvent(new Event("change", { bubbles: true }));
    }
  });
})();
