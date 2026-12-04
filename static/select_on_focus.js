// A field marked data-select-on-focus has its words selected when it is focused, so a link
// shown once (an invitation's) is copied whole. (An onfocus attribute in account.html until
// audit-fixes-2, so the hearth's pages may refuse any script written inline.)
(() => {
  for (const field of document.querySelectorAll("[data-select-on-focus]")) {
    field.addEventListener("focus", () => field.select());
  }
})();
