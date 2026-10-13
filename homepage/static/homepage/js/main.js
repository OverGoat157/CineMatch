"use strict";

// Год обновляется на всех страницах, наследующих base.html.
const yearElement = document.getElementById("current-year");
if (yearElement) {
  yearElement.textContent = new Date().getFullYear();
}
