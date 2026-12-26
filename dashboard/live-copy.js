"use strict";
for (const button of document.querySelectorAll("details button")) {
  button.addEventListener("click", async () => {
    const input = button.previousElementSibling.querySelector("input");
    try {
      await navigator.clipboard.writeText(input.value);
      button.textContent = "Kopiert";
    } catch {
      input.focus();
      input.select();
      button.textContent = "Markiert · bitte manuell kopieren";
    }
  });
}
